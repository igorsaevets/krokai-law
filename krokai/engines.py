# -*- coding: utf-8 -*-
"""K089: what THIS install cannot do, and the one command that adds it - for `doctor` and every refusal.

🔴 `pip install krokai` - the command PyPI's own page prints at the top of krokai's page (read 2026-12-04) - installs
no optional library: the dependencies are optional on purpose (pyproject.toml). Measured on that bare install (K089,
`k089_layouts.py`, a fresh venv per layout): `doctor` printed STATUS: READY and exited 0; then `fetch` stopped «`requests`
is not installed» (exit 1), `fetch-precedent` the same (exit 3), `check` marked a .docx draft NOT READ, and a quotation
from a PDF source came back NOT FOUND - «the shape a fabrication makes» - because the PDF was never read. A READY that is
not ready is the false green this package exists to stop; `doctor` now names what is lost and says LIMITED.

The advice every surface printed was `pip install <name>`: the pip first on PATH, which may serve another Python, and
the wrong environment for a pipx or uv tool install (neither has its own pip on PATH). So the command is built here, once,
for the Python and the layout THIS krokai runs from:

* pip layout  -> `<python> -m pip install "krokai[<extras>]==<this version>"`. The pin is the K003 lesson: when an extra
  cannot be satisfied, pip does not fail - it walks back to an OLDER krokai whose extra resolves. Pinned, it fails loudly.
* pipx        -> `pipx inject krokai <packages>` (pipx's documented way to add packages to an app's environment).
* uv tool     -> `uv tool install "krokai[all]"`: uv REPLACES the tool environment on a re-install, so a narrower extra
  would drop the ones already there, and a version pin would hold every later `uv tool upgrade` (uv docs: «Tool upgrades
  will respect the version constraints provided when installing the tool»).
* git clone, copied folder, editable install -> `<python> -m pip install <packages>`: never `krokai[...]`, which would put
  a second krokai into site-packages beside the one running.
"""
import functools
import os
import shutil
import sys

# The extras of pyproject.toml, by the pip names they install. 🔴 A change there changes this table:
# `suite_k089_engines` reads pyproject.toml back against it.
EXTRAS = (("pdf", ("pypdf", "pymupdf")), ("docx", ("mammoth",)), ("fetch", ("requests",)))

# What each lost capability stops - every clause measured on the bare install (module docstring).
LOST = (
    ("fetch", "no `requests`", "download law",
     "nothing can be downloaded: `fetch` and `fetch-precedent` stop before any request, `doctor --probe-sites` "
     "skips its probes"),
    ("docx", "no `mammoth`", "read a Word file",
     "a Word file (.docx, .docm, .dotx, .dotm) is never read: `check` marks such a draft NOT READ, and one among your "
     "sources is left out of the corpus"),
    ("pdf", "no PDF engine", "read a PDF",
     "a PDF is never read: one among your sources is left out, so a quotation from it comes back NOT FOUND - the "
     "shape a fabrication makes - and `fetch-precedent` cannot read the decision it downloads"),
)


def _importable(name):
    try:
        __import__(name)
        return True
    except Exception:                                          # noqa: BLE001 - a broken install is an absent one
        return False


def present():
    """{pip name: installed?} for the four packages the extras install - by importing them, never by metadata."""
    from . import _pdfengine
    out = {"pypdf": _importable("pypdf"), "mammoth": _importable("mammoth"), "requests": _importable("requests")}
    try:
        _pdfengine.load()
        out["pymupdf"] = True
    except Exception:                                          # noqa: BLE001
        out["pymupdf"] = False
    return out


def lost(have):
    """The capabilities this install has lost, as LOST rows. PDF is lost only with BOTH engines absent."""
    gone = {"fetch": not have.get("requests"), "docx": not have.get("mammoth"),
            "pdf": not (have.get("pypdf") or have.get("pymupdf"))}
    return [row for row in LOST if gone[row[0]]]


def missing_packages(have):
    """The pip names of the extras' packages that are not installed, in EXTRAS order."""
    return [p for _x, pkgs in EXTRAS for p in pkgs if not have.get(p)]


@functools.lru_cache(maxsize=None)
def _layout():
    from .upgrade import detect_layout                         # git / copy need no `git` call here, but one is cheap
    return detect_layout()[0]


def _python(which=shutil.which, exe=None, windows=None):
    """How to name THIS interpreter in a command: `python` when that name on PATH is this very file, else the path."""
    exe = exe or sys.executable
    windows = (os.name == "nt") if windows is None else windows
    for name in ("python", "python3"):
        found = which(name)
        if found:
            try:
                if os.path.samefile(found, exe):
                    return name
            except OSError:
                pass
    if " " not in exe:
        return exe
    # A path with a space needs quotes - and PowerShell runs a quoted path only behind `&`.
    return ('& "%s"' if windows else '"%s"') % exe


def install_command(packages, layout=None, python=None, version=None):
    """The one command that adds `packages` (pip names from EXTRAS) to the Python THIS krokai runs on."""
    pkgs = [p for _x, ps in EXTRAS for p in ps if p in packages]
    if not pkgs:
        return ""
    layout = layout or _layout()
    if layout == "uv":
        return 'uv tool install "krokai[all]"'
    if layout == "pipx":
        return "pipx inject krokai " + " ".join(pkgs)
    py = python or _python()
    if layout == "pip":
        from . import __version__
        extras = [x for x, ps in EXTRAS if any(p in pkgs for p in ps)]
        label = "all" if len(extras) == len(EXTRAS) else ",".join(extras)
        return '%s -m pip install "krokai[%s]==%s"' % (py, label, version or __version__)
    return "%s -m pip install %s" % (py, " ".join(pkgs))


def command_for(extra):
    """`install_command` for one extra's packages - the line a refusal prints («Install it: …»)."""
    return install_command(dict(EXTRAS)[extra])
