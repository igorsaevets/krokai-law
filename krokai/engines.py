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


def install_command(packages, layout=None, python=None, version=None, ocr=None):
    """The one command that adds `packages` (pip names from EXTRAS) to the Python THIS krokai runs on."""
    pkgs = [p for _x, ps in EXTRAS for p in ps if p in packages]
    if not pkgs:
        return ""
    layout = layout or _layout()
    if layout == "uv":
        # K007: a uv re-install keeps only what the command names - measured (uv 0.13.10): a package added with
        # `--with` survives `uv tool upgrade` (it is in the receipt) and is GONE after a `uv tool install` without it.
        return 'uv tool install "krokai[all]"' + (_UV_WITH if (_installed("rapidocr") if ocr is None else ocr) else "")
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


# ------------------------------------------------------------------------------------------------------ OCR (K007)
# 🔴 K007: `doctor` printed «RapidOCR installed» whenever `rapidocr` IMPORTED - and rapidocr loads its engine only when
# the first page is read. Read in rapidocr 3.10.0's own wheel (2026-12-04): `inference_engine/base.py` `get_engine`
# imports onnxruntime there, and even `RapidOCR()` loads no model until the first call; its install guide: «rapidocr>=2.0.6
# 中不再将 ONNX Runtime 库作为依赖包，但是仍然是默认推理引擎» (no longer a dependency, still the default engine). Measured
# (`k007_ocr_layouts.py`, a fresh venv per state): rapidocr without onnxruntime, an onnxruntime that does not load, and
# OCR without PyMuPDF each printed «installed»; then a broken-font PDF's TRUE quotation came back NOT FOUND - the shape a
# fabrication makes - behind «!! Type 3 repair FAILED», and `krokai fix-pdf` died in a traceback. So the doctor loads
# what a repair loads, in the order the repair loads it, and names what stops it.
# OCR stays OUTSIDE the extras (K003): onnxruntime ships wheels only, for a new Python months late, and pip answers an
# extra it cannot satisfy by installing an OLDER krokai. Its command names no krokai (uv aside - see `ocr_command`).
OCR = ("numpy", "rapidocr", "onnxruntime")      # pip names; rapidocr's default engine is onnxruntime (its config.yaml)
_UV_WITH = " --with rapidocr --with onnxruntime"


def _installed(name):
    """Is the package there at all - found, not imported (a found package that fails to import is not «absent»)."""
    import importlib.util
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _first(exc):
    line = (str(exc).strip().splitlines() or [""])[0]
    return "%s: %s" % (type(exc).__name__, line) if line else type(exc).__name__


@functools.lru_cache(maxsize=None)
def ocr_problems():
    """What stops an OCR repair here: ((name, None | the error line), ...) - None = not installed, a line = installed
    and it does not load. Empty = a repair runs. Loaded once per process, in the repair's own order: PyMuPDF renders
    the page, numpy holds the picture, rapidocr reads it on its default engine, onnxruntime."""
    import importlib
    from . import _pdfengine
    out = []
    try:
        _pdfengine.load()
    except ImportError:
        out.append(("PyMuPDF", None))
    except Exception as exc:                                   # noqa: BLE001 - whatever stops the load stops a repair
        out.append(("PyMuPDF", _first(exc)))
    no_numpy = False
    for name, load in (("numpy", lambda: importlib.import_module("numpy")),
                       ("rapidocr", lambda: importlib.import_module("rapidocr").RapidOCR),
                       ("onnxruntime", lambda: importlib.import_module("onnxruntime"))):
        if not _installed(name):
            out.append((name, None))
            no_numpy = no_numpy or name == "numpy"
            continue
        if no_numpy:                                           # both import numpy first: their own load is unknown
            continue
        try:
            load()
        except Exception as exc:                               # noqa: BLE001
            out.append((name, _first(exc)))
    return tuple(out)


def ocr_command(packages, layout=None, python=None):
    """The one command that adds OCR's own packages to THIS krokai's Python - never an extra, never krokai (K003)."""
    pkgs = [p for p in OCR if p in packages]
    if not pkgs:
        return ""
    layout = layout or _layout()
    if layout == "uv":                                         # uv rebuilds the tool environment: name all it keeps
        return 'uv tool install "krokai[all]"' + _UV_WITH
    if layout == "pipx":
        return "pipx inject krokai " + " ".join(pkgs)
    return "%s -m pip install %s" % (python or _python(), " ".join(pkgs))


def ocr_why(probs):
    gone = [n for n, err in probs if err is None]
    parts = ["%s %s not installed" % (", ".join(gone), "is" if len(gone) == 1 else "are")] if gone else []
    return "; ".join(parts + ["%s is installed but does not load (%s)" % (n, err) for n, err in probs if err])


def ocr_line(probs):
    """One line for a refusal: what stops OCR and the command(s) that add the missing pieces."""
    gone = [n for n, err in probs if err is None]
    cmds = [c for c in (ocr_command(gone), command_for("pdf") if "PyMuPDF" in gone else "") if c]
    return "OCR cannot run here - %s%s" % (ocr_why(probs), ("; add %s:  %s" % ("them" if len(gone) > 1 else "it",
                                                                             "   and   ".join(cmds))) if cmds else "")


def ocr_fix(probs):
    """K089b: `ocr_line` as (why, do) - a broken-font PDF whose cipher was kept is named beside the verdicts it can
    change, with what stops OCR and the command(s) that add the missing pieces."""
    gone = [n for n, err in probs if err is None]
    cmds = [c for c in (ocr_command(gone), command_for("pdf") if "PyMuPDF" in gone else "") if c]
    return ("OCR cannot run here - %s" % ocr_why(probs),
            ("Add %s:  %s" % ("them" if len(gone) > 1 else "it", "   and   ".join(cmds))) if cmds
            else "Repair the OCR engine that does not load, and run again.")


def ocr_doctor_lines(probs, python_version=None):
    """The doctor's OCR block under the library table - nothing at all when a repair runs."""
    if not probs:
        return []
    gone = [n for n, err in probs if err is None]
    if "rapidocr" in gone:
        lines = ["   OCR - the repair of a PDF whose font is broken - is not installed; it is never part of krokai[all]."]
    else:
        lines = ["   🔴 OCR is installed and cannot run: a PDF whose font is broken (Type 3 with no Unicode map, as a printer "
                 "driver saves it) stays a cipher, and a quotation from it comes back NOT FOUND - the shape a "
                 "fabrication makes:"]
        for n, err in probs:
            lines.append("      %-12s %s" % (n, "installed, does not load: " + err if err else
                                             "MISSING - the repair renders each page with it; the command above adds it"
                                             if n == "PyMuPDF" else "MISSING"))
    pkgs = [n for n in OCR if n in gone]
    if pkgs:
        lines.append("   one command completes OCR, into the Python this krokai runs on:")
        lines.append("      " + ocr_command(pkgs))
    if "onnxruntime" in gone:
        lines.append("   (If pip finds no onnxruntime for Python %d.%d, OCR waits for its wheels; every other reader works "
                     "without it.)" % (python_version or sys.version_info[:2]))
    return lines
