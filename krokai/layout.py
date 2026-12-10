# -*- coding: utf-8 -*-
"""How this copy of krokai was installed - pip, pipx, uv, a git clone or a plain copy - read from the install itself.

K194b (2026-12-10): moved here VERBATIM from `upgrade` (the command that updates krokai), nothing in it changed.
`engines` (reading files) asks which layout this is to name the command that installs an optional engine, and it
imported the whole upgrade command for that - an import pointing up two layers. This module needs nothing but the
standard library; `upgrade` imports every name back, the same objects (the K114 suite calls them there)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.parse

__all__ = ["detect_layout", "MANAGERS"]

KROKAI_REMOTE_MARKER = "krokai-law"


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
