# -*- coding: utf-8 -*-
"""The one folder walker: which files under a set of folders krokai reads, in an order that does not depend on the disk.

K194 (2026-12-10): `walk` and `walk_error` lived in `corpus`, and `form_dump`, `repair` and `sidecar` - modules that
read files, a layer below the corpus - imported them from there, so reading a PDF form pulled the corpus index (and the
import cycle K188 measured) for a call to `os.walk`. `corpus` re-exports both names (its `__all__`), so
`from krokai.corpus import walk` (hooks/session_anchor.py) keeps working. The code is unchanged; its incidents moved
with it.
"""
import os

__all__ = ["walk", "walk_error"]


def walk_error(err):
    """`os.walk` swallows an unreadable directory SILENTLY unless told otherwise (R76, #324):
    a permissions error on one folder removed its whole subtree from the corpus with no
    printed sign, and a source that is not indexed produces NOT_FOUND - the fabrication
    signal - for honest quotations. Loud, never fatal: one bad directory must not kill a
    scan. Shared by every walker in the package."""
    print("  !! unreadable directory: %s (%s)"
          % (getattr(err, "filename", None) or "?", getattr(err, "strerror", None) or err))


def walk(roots, exts, skip_dirs=()):
    seen = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root, onerror=walk_error):
            # sorted: the corpus index order - and therefore which duplicate a global search
            # hits FIRST - must not depend on the filesystem's mood (R76, #324 second half).
            dirnames[:] = sorted(d for d in dirnames
                                 if d not in skip_dirs and not d.startswith("."))
            for fn in sorted(filenames):
                if fn.startswith("~$") or not fn.lower().endswith(exts):
                    continue
                p = os.path.join(dirpath, fn)
                k = os.path.normcase(os.path.abspath(p))
                if k not in seen:
                    seen.add(k)
                    yield p
