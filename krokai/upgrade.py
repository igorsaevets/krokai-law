# -*- coding: utf-8 -*-
"""`krokai upgrade` — bring THIS install to the latest release, whichever install layout it is.

WHY THIS IS A SUBCOMMAND AND NOT A DOCUMENTED PROCEDURE
--------------------------------------------------------
This toolkit ships in four shapes on purpose — a pip install, an editable pip install
(`pip install -e .` for developers), a git clone, and a folder the user has to copy because
the machine refuses `pip install`. Each has a different update command. Documenting four
commands and asking the user to pick invites the same failure as documenting "add this block
to settings.json": the wrong one is chosen and the mechanism goes silent.

One subcommand detects the layout and does the right thing.

THE ASSISTANT-FIRST FLOW
------------------------
If the user pastes the repository URL to an AI assistant and says "update this":

    python -m krokai upgrade           # if pip-installed or clone on PATH
    python <clone>/krokai upgrade      # from the clone directory

That is enough. `upgrade` reports the current version, the latest on PyPI, and the layout it
detected before it does anything, so the assistant can echo those facts to the user rather
than paraphrasing "updated successfully".

WHAT IT DOES
------------
- **pipx / uv tool layouts** (K114): the venv that holds the package carries `pipx_metadata.json`
  or `uv-receipt.toml` beside its `pyvenv.cfg`, and has NO pip (measured 2026-11-29) - so the
  pip command failed there. The update is delegated to the manager that owns the venv:
  `pipx upgrade krokai` / `uv tool upgrade krokai`. Measured on throwaway installs: uv keeps an
  install pinned with `uv tool install krokai==X` («Nothing to upgrade», exit 0) and, on Windows,
  cannot replace the `krokai.exe` launcher while it runs (exit 1, the package itself updated) -
  so the version is read back from a fresh process and both cases are named with their command.
- **pip layout** (non-editable install under `site-packages`/`dist-packages`): runs
  `pip install -U krokai`.
- **editable pip layout** (`pip install -e .` — detected via PEP 610 `direct_url.json`):
  treated as the underlying git clone if the source dir is a repo, else as copy.
- **git layout** (repository root has a `.git` folder or file, AND its `origin` remote
  points at the krokai-law repository): runs `git pull --ff-only` in that root, after a
  pre-flight of `git status --porcelain` and ahead/behind against upstream.
- **copy layout** (none of the above): prints how to re-copy the folder from GitHub and
  exits non-zero, because a copied folder is not an installer's problem to solve.

Then, if a `casefile.json` is reachable from the current directory, refreshes the hooks in
that matter, and its assistant block when the matter has one (K114: before, the block stayed
as the version that wrote it) — in a FRESH SUBPROCESS so the new post-upgrade code runs, not stale in-memory
0.x code. This is the T58 panel fix (Codex + Spark 11 + Spark 12 named it); the previous
version re-imported `krokai.install.main` in-process and would have silently written a stale
`settings.json` the first time a future release changed the hook shape.

Finally: prints the top entry from the CHANGELOG so the reader knows what changed.

ALWAYS SAFE ON FAILURE
----------------------
Every path that could fail (network to PyPI, git pull with local commits, pip on a PEP 668
externally-managed environment) exits non-zero and prints the exact command to run by hand.
The update tool never "repairs" a state it does not understand.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

from . import __version__

__all__ = ["cmd_upgrade", "detect_layout", "pypi_latest"]

CHANGELOG_URL = "https://raw.githubusercontent.com/igorsaevets/krokai-law/main/CHANGELOG.md"
KROKAI_REMOTE_MARKER = "krokai-law"

_HEADING_RE = re.compile(r"^##\s*\[(?P<v>[0-9][^\]]*)\]", re.M)


def _editable_source_dir():
    """If this install is a PEP 660 editable install, return its source directory.
    Else None. Uses PEP 610 `direct_url.json` — the authoritative signal, not a filesystem hint.
    """
    try:
        from importlib.metadata import distribution, PackageNotFoundError
    except Exception:
        return None
    try:
        dist = distribution("krokai")
    except Exception:
        return None
    try:
        raw = dist.read_text("direct_url.json")
    except Exception:
        return None
    if not raw:
        return None
    try:
        info = json.loads(raw)
    except ValueError:
        return None
    if not info.get("dir_info", {}).get("editable"):
        return None
    url = info.get("url") or ""
    if not url.startswith("file://"):
        return None
    path = urllib.parse.unquote(url[len("file://"):])
    # Windows: file:///C:/foo -> `/C:/foo`; strip the leading `/`.
    if os.sep == "\\" and re.match(r"^/[A-Za-z]:", path):
        path = path[1:]
    return os.path.normpath(path) if os.path.isdir(path) else None


def _remote_names_krokai(root):
    """True when the git repo at `root` has an origin remote naming krokai-law."""
    try:
        out = subprocess.check_output(
            ["git", "-C", root, "remote", "-v"], text=True, stderr=subprocess.STDOUT, timeout=8)
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False
    return KROKAI_REMOTE_MARKER in out.lower()


def _has_git_meta(root):
    """.git can be a directory (regular clone) or a plain-text file (worktree/submodule).
    Both are valid git repos. Codex T58 named this asymmetry.
    """
    p = os.path.join(root, ".git")
    return os.path.isdir(p) or os.path.isfile(p)


MANAGERS = (("pipx", "pipx_metadata.json", ["pipx", "upgrade", "krokai"]),
            ("uv", "uv-receipt.toml", ["uv", "tool", "upgrade", "krokai"]))


def _venv_root(start):
    """The virtual environment folder holding `start` (the one with `pyvenv.cfg`), or None."""
    cur = os.path.abspath(start)
    for _ in range(5):
        if os.path.isfile(os.path.join(cur, "pyvenv.cfg")):
            return cur
        up = os.path.dirname(cur)
        if up == cur:
            break
        cur = up
    return None


def detect_layout(pkg_dir=None):
    """Return `(layout, root)` where layout is one of "pip" | "pipx" | "uv" | "git" | "copy".

    Detection order matters. Editable-first stops the layout confusion Spark 11 named:
    an editable install whose source is a git checkout would otherwise `git pull` the
    developer's own tree. `site-packages` check is a PATH-COMPONENT test, not a substring,
    so `~/my-site-packages-project/krokai` does not misdetect as pip. Git-layout requires
    the remote to name `krokai-law`, so a copied folder placed inside an unrelated user
    repo cannot be `git pull`-ed.
    """
    # 1. PEP 660 editable install: authoritative via direct_url.json.
    src = _editable_source_dir()
    if src is not None:
        if _has_git_meta(src) and _remote_names_krokai(src):
            return "git", src
        return "copy", src

    here = pkg_dir or os.path.dirname(os.path.abspath(__file__))     # .../krokai
    root = os.path.dirname(here)                          # site-packages OR clone root

    # 2. Non-editable install: path-COMPONENT check. K114: a pipx or uv tool venv is a
    #    site-packages install too, but has no pip - its manager's marker decides first.
    parts = os.path.normpath(root).replace(os.sep, "/").lower().split("/")
    if "site-packages" in parts or "dist-packages" in parts:
        venv = _venv_root(root)
        for name, marker, _cmd in MANAGERS:
            if venv and os.path.isfile(os.path.join(venv, marker)):
                return name, venv
        return "pip", root

    # 3. Git clone whose remote actually names krokai-law.
    if _has_git_meta(root) and _remote_names_krokai(root):
        return "git", root

    # 4. Everything else: unmanaged copy. Includes copy-inside-git-repo (safe: no pull).
    return "copy", root


def pypi_latest(timeout=15):
    """Latest krokai version on PyPI, or None if PyPI is unreachable.

    None is not a failure — it is a plain fact that gets printed. The layout tool (pip/git)
    asks its own registry when it runs, so the update itself does not depend on this probe.

    K114: the same request and the same reading as the daily notice (`update_check`), so `upgrade`
    and the notice can never name two different «latest» versions; the answer is cached for the
    notice unless a switch turned the check off. A cached answer is never passed off as fresh: a
    failed request returns None.
    """
    try:
        from . import update_check as uc
        fetch = lambda: uc.fetch_index(timeout=timeout)    # noqa: E731
        if uc.switched_off():
            return uc.facts_from_index(fetch())["latest"]
        st = uc.remember_upgrade(fetch=fetch)
        return None if st.get("error") else st.get("latest")
    except Exception:
        return None


def _top_changelog_from_text(txt):
    hits = list(_HEADING_RE.finditer(txt))
    if not hits:
        return None, ""
    end = hits[1].start() if len(hits) > 1 else len(txt)
    return hits[0].group("v"), txt[hits[0].end():end].strip()


def _read_changelog(root):
    """`(version, body)` of the topmost entry, from local clone if available, else GitHub raw."""
    p = os.path.join(root, "CHANGELOG.md")
    if os.path.isfile(p):
        try:
            return _top_changelog_from_text(io.open(p, encoding="utf-8", errors="replace").read())
        except OSError:
            pass
    try:
        with urllib.request.urlopen(CHANGELOG_URL, timeout=15) as r:
            return _top_changelog_from_text(r.read().decode("utf-8", "replace"))
    except Exception:
        return None, ""


def _git_preflight(root):
    """Return `(ok, message)`. When not ok, message tells the user what to fix.

    A bare `git pull --ff-only` prints a cryptic fatal for the same non-zero exit whether the
    tree is dirty, diverged, upstream is missing, or the network failed. Three panel channels
    named this; the fix is to enrich the diagnosis before touching the network.
    """
    try:
        dirty = subprocess.check_output(
            ["git", "-C", root, "status", "--porcelain"], text=True, timeout=8)
    except Exception as exc:
        return False, "git status failed: %s" % exc
    if dirty.strip():
        return False, ("your git checkout has uncommitted changes; refusing to pull.\n"
                       "  Fix:  cd \"%s\" && git stash push -m 'krokai pre-upgrade' && "
                       "krokai upgrade && git stash pop" % root)
    try:
        # left = commits on local not upstream, right = commits on upstream not local
        counts = subprocess.check_output(
            ["git", "-C", root, "rev-list", "--left-right", "--count", "HEAD...@{u}"],
            text=True, stderr=subprocess.STDOUT, timeout=8).strip().split()
        left, right = int(counts[0]), int(counts[1])
    except Exception:
        # No upstream configured, or a very old git — let the pull surface the error.
        return True, ""
    if left and right:
        return False, ("your branch has diverged from upstream by %d local and %d remote "
                       "commit(s). Refusing to fast-forward.\n"
                       "  Fix:  cd \"%s\" && git log --oneline HEAD..@{u}  (inspect); "
                       "then decide `git rebase` or `git reset --hard @{u}` explicitly."
                       % (left, right, root))
    if left:
        return False, ("your branch is %d local commit(s) ahead of upstream. `krokai upgrade` "
                       "will not merge or rebase.\n"
                       "  Fix:  push, or `git reset --hard @{u}` explicitly if the commits "
                       "were not meant to keep." % left)
    return True, ""


def _locked_launchers(dirs=None):
    """Windows: the `krokai.exe` launchers pip would have to replace that a running process holds open.

    🔴 Measured 2026-11-29 (K114, a throwaway venv): `krokai upgrade` run through the venv's own
    krokai.exe made pip move the package aside (`~rokai`), fail on the locked krokai.exe (WinError 32)
    and leave the install broken - «No module named 'krokai'», pip «Ignoring invalid distribution
    ~rokai». pip protects itself the same way (it refuses `pip.exe install -U pip` and asks for
    `python -m pip`). Opening the file for writing is the test: it fails exactly while it is running."""
    if os.name != "nt":
        return []
    import sysconfig
    given, dirs = dirs, []
    for scheme in (() if given is not None else (None, "nt_user")):
        try:
            d = sysconfig.get_path("scripts", scheme) if scheme else sysconfig.get_path("scripts")
        except KeyError:
            continue
        if d and d not in dirs:
            dirs.append(d)
    locked = []
    for d in (given if given is not None else dirs):
        p = os.path.join(d, "krokai.exe")
        if os.path.isfile(p):
            try:
                with open(p, "r+b"):
                    pass
            except OSError:
                locked.append(p)
    return locked


def _cmd_for(layout, root):
    if layout == "pip":
        return "%s -m pip install -U krokai" % sys.executable
    if layout == "git":
        return "git -C \"%s\" pull --ff-only" % root
    for name, _marker, cmd in MANAGERS:
        if layout == name:
            return " ".join(cmd)
    return "manual re-copy (see the printed instructions)"


def _run_update(layout, root):
    if layout == "pip":
        return subprocess.call([sys.executable, "-m", "pip", "install", "-U", "krokai"])
    for name, _marker, cmd in MANAGERS:
        if layout == name:
            exe = shutil.which(cmd[0])
            if not exe:
                print("\n`%s` is not on PATH, so this %s install cannot be updated from here. Run it where "
                      "%s is installed:\n  %s" % (cmd[0], name, cmd[0], " ".join(cmd)))
                return 1
            return subprocess.call([exe] + cmd[1:])
    if layout == "git":
        ok, msg = _git_preflight(root)
        if not ok:
            print("\n%s" % msg)
            return 1
        return subprocess.call(["git", "pull", "--ff-only"], cwd=root)
    return 1


def _refresh_hooks(a):
    """Re-run `install-hooks` so `settings.json` points at the freshly downloaded scripts.

    🔴 T58 panel fix: this runs in a FRESH SUBPROCESS, not by importing `krokai.install` in
    process. After `pip install -U`, the current interpreter still holds the OLD in-memory
    module objects — `sys.modules` does not reload from disk. For 0.7.7→0.8.0 the shape is
    unchanged so an in-memory call would have worked, but the first future release that
    renames a hook or changes the settings shape would silently write a stale settings.json.
    Codex + Spark 11 + Spark 12 + agy 36flash all named this. The subprocess spawn runs the
    new code by definition. Silently skipped if the current tree has no `casefile.json`.
    """
    from .config import find_config
    cfgp = find_config(getattr(a, "dir", None) or os.getcwd())
    if not cfgp:
        print("\nno casefile.json in the current tree — hooks were NOT refreshed.")
        print("Run  krokai install-hooks  from inside your matter to point the hooks at the "
              "new copy.")
        return
    matter = os.path.dirname(cfgp)
    print("\nrefreshing hooks in matter: %s" % matter)
    # 🔴 R77 (#342, four channels): NOT `-m krokai`. The subprocess inherits the MATTER's cwd,
    # and for a clone or copy layout the package is not on that interpreter's sys.path - so the
    # refresh died with ModuleNotFoundError on exactly the installs the upgrade had just
    # updated. `python <package-dir>` runs `__main__.py` in every layout; its own docstring
    # names both invocation paths, and the copy-layout advice below already used this form.
    pkg = os.path.dirname(os.path.abspath(__file__))
    cmd = [sys.executable, pkg, "install-hooks",
           "--scope", getattr(a, "scope", "project"), "--dir", matter]
    try:
        subprocess.check_call(cmd, env=_fresh_env())
    except subprocess.CalledProcessError as exc:
        print("install-hooks exited %d. Run by hand:\n  %s" % (exc.returncode, " ".join(cmd)))
    # K114 (G3): the assistant block is the matter's standing instruction and was left as the version
    # that wrote it. Refreshed by the NEW code (fresh process), only between krokai's own markers -
    # whose first line says everything between them is rewritten - and only where a block exists:
    # a matter made with --no-claude-md does not get one here.
    block = _block_file(matter)
    if not block:
        print("no krokai assistant block in this matter's CLAUDE.md / AGENTS.md - none added "
              "(`krokai init . --claude-md-only` adds one).")
        return
    cmd = [sys.executable, pkg, "init", matter, "--claude-md-only"]
    try:
        subprocess.check_call(cmd, env=_fresh_env())
    except subprocess.CalledProcessError as exc:
        print("the assistant block refresh exited %d. Run by hand:\n  %s" % (exc.returncode, " ".join(cmd)))


def _fresh_env():
    """The processes `upgrade` starts are part of the upgrade: none of them prints the update notice."""
    return dict(os.environ, KROKAI_UPDATE_CHECK="0")


def _installed_version():
    """The version a FRESH process reports - what the update left on disk, not this process's
    in-memory `__version__` (the old modules stay loaded here). None when it cannot be read."""
    try:
        out = subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)), "--version"],
                             capture_output=True, text=True, timeout=120, env=_fresh_env()).stdout
    except Exception:
        return None
    m = re.search(r"krokai\s+(\S+)", out or "")
    return m.group(1) if m else None


def _block_file(matter):
    """The matter's file holding krokai's assistant block, or None."""
    from .sentinel import CLAUDE_BEGIN      # K194: not `.cli` - the whole command line for one string
    for fn in ("CLAUDE.md", "AGENTS.md"):
        try:
            if CLAUDE_BEGIN in io.open(os.path.join(matter, fn), encoding="utf-8", errors="replace").read():
                return os.path.join(matter, fn)
        except OSError:
            continue
    return None


def cmd_upgrade(a):
    """The subcommand. Argparse args: `--dry-run`, `--skip-hooks`, `--scope`, `--dir`."""
    layout, root = detect_layout()
    latest = pypi_latest()

    # Report the facts BEFORE doing anything. An assistant that prints "updated successfully"
    # is exactly the failure mode this whole toolkit exists to prevent one level up; the
    # update subcommand does not get to make the same mistake.
    print("current install")
    print("  version : %s" % __version__)
    print("  layout  : %s" % layout)
    print("  root    : %s" % root)
    print("  pypi    : %s" % (latest or "unreachable"))
    if latest and latest == __version__:
        print("\nyou are already on the latest release.")

    if getattr(a, "dry_run", False):
        print("\n--dry-run: nothing was executed. The command that WOULD run:")
        print("  " + _cmd_for(layout, root))
        if layout == "pip" and _locked_launchers():
            print("  (not through krokai.exe on Windows - a real run stops before pip and names "
                  "`\"%s\" -m krokai upgrade`)" % sys.executable)
        if not getattr(a, "skip_hooks", False):
            print("  (then, out-of-process in the current matter: krokai install-hooks, and "
                  "krokai init <matter> --claude-md-only where the matter has an assistant block)")
        return 0

    if layout == "copy":
        print("\nThis install is not tracked by git or pip. To update:")
        print("  1. Download the latest ZIP:")
        print("     https://github.com/igorsaevets/krokai-law/archive/refs/heads/main.zip")
        print("  2. Unpack it and replace the contents of:")
        print("     %s" % root)
        pkg_dir = os.path.dirname(os.path.abspath(__file__))
        print("  3. Re-register the hooks in your matter:")
        print("     python \"%s\" install-hooks" % pkg_dir)
        return 1

    locked = _locked_launchers() if layout == "pip" else []
    if locked:
        print("\n🔴 not started - nothing was changed. Windows keeps %s open while krokai runs through it, "
              "and pip cannot replace an open file: measured, pip then left the install broken. Run the "
              "same upgrade through Python instead, so no krokai.exe is running:\n  \"%s\" -m krokai upgrade"
              % (locked[0], sys.executable))
        return 1

    if latest and latest != __version__:
        print("\nupdating %s -> %s" % (__version__, latest))
    else:
        print("\nrefreshing the install")

    ret = _run_update(layout, root)
    # K114: what the update left on disk, read by a fresh process - the installer's exit code alone
    # misreports both uv cases measured on 2026-11-29 (a pin kept with exit 0; a launcher it could
    # not replace with exit 1 after the package itself was updated).
    now_v = _installed_version()
    moved = bool(now_v) and now_v != __version__
    print("\nnow installed: krokai %s" % (now_v or "unknown (a fresh `krokai --version` did not answer)"))
    if ret != 0 and layout == "uv" and moved:
        print("🟡 uv exited %d after installing %s. On Windows that is how uv reports a `krokai.exe` it "
              "could not replace while krokai itself was running (measured 2026-11-29); the old launcher "
              "runs the new version. To finish, run once from a terminal - not through krokai:\n"
              "  uv tool upgrade krokai" % (ret, now_v))
    elif ret != 0:
        # Handle PEP 668: pip refuses on system Python of Debian 12+/Ubuntu 23.04+.
        if layout == "pip":
            print("\n🔴 If pip printed 'error: externally-managed-environment', this is a system "
                  "Python protected by PEP 668. Two safe options:")
            print("  a) `%s -m pip install -U --user krokai`  (user site)" % sys.executable)
            print("  b) install into a virtual environment: "
                  "`python -m venv .venv && .venv/bin/pip install -U krokai`")
        return ret
    elif not moved and latest and latest != __version__:
        if layout == "uv":
            print("uv kept %s: `uv tool upgrade` keeps a version the install was pinned to (`uv tool install "
                  "krokai==%s`; measured 2026-11-29). To take %s:\n  uv tool install krokai@latest"
                  % (__version__, __version__, latest))
        else:
            print("the installer kept %s - its own output above says why." % __version__)

    v_top, body = _read_changelog(root)
    if v_top:
        print("\n--- what changed in %s ---" % v_top)
        for line in body.splitlines()[:40]:
            print(line)
        print("---")

    if not getattr(a, "skip_hooks", False):
        _refresh_hooks(a)

    print("\n🔴 hooks take effect at the NEXT session start, not this one.")
    if moved:
        print("🔴 re-run `krokai check` before anything is filed: verdicts can change between versions "
              "(REPORT.md names the version that graded it).")
    return 0
