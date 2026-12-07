"""A file another program holds for a moment no longer stops a command on Windows (K107c).

🔴 K107c - every write krokai makes is atomic: a temp file, then ``os.replace`` onto the real name (the
library index, the law register, the bank, the CLAUDE.md block, a cache), and an intake MOVES a download
from the inbox into the library the same way. On Windows a replace fails while ANY other handle is open on
the target - an antivirus checking a file krokai wrote a moment ago, a sync client, a second krokai run
reading the index, an editor - and fails on the source while a handle without delete sharing is open on it.
Measured on Windows 11 (K107c, a handle held with each share mode): a held target -> WinError 5 whatever the
holder's share mode, a held source -> WinError 32, a folder with an open file inside -> WinError 5, and
Python's own ``open(path, "rb")`` of the target is such a holder. K107 measured 4 of these crashes in ~54
suite runs under copy load: a traceback, and an intake stopped half way left a law file in the library that
the register did not know.

Here a replace, a move or a delete is retried for a bounded time (``WAIT``, the pause doubling from 10 ms to
0.5 s) and then stops with ``FileHeld``: a message that names the file and, through Windows' Restart Manager,
the program that holds it (measured: no administrator rights needed; a child process holding the file is
named with its pid). A read-only target and a folder in the way answer WinError 5 too, but no waiting frees
them - they are named at once. ``FileHeld`` is a ``PermissionError``, so every ``except OSError`` that
already took the old error still takes it.

POSIX: rename(2) and unlink(2) are not blocked by open files, so ``os.replace`` / ``os.remove`` are called
once, exactly as before - no retry, the same exception.
"""
from __future__ import annotations

import errno
import os
import time

WINDOWS = os.name == "nt"
WAIT = 5.0                      # seconds a command waits for a held file before it stops
_FIRST, _CAP = 0.01, 0.5        # the pause doubles from _FIRST up to _CAP
_HELD = (5, 32, 33)             # ERROR_ACCESS_DENIED, ERROR_SHARING_VIOLATION, ERROR_LOCK_VIOLATION
_UNNAMED = ("no program named itself - often an antivirus checking a new file, a sync client such as "
            "OneDrive or Dropbox, or the file open in another program")


class FileHeld(PermissionError):
    """A command stopped on a file: held past ``WAIT`` seconds, read-only, or a folder in the way.
    ``message`` is for the user; ``path`` the file; ``holders`` the programs Windows named."""

    def __init__(self, message, path, holders=(), waited=0.0):
        PermissionError.__init__(self, errno.EACCES, message)
        self.message = message
        self.path = path
        self.holders = list(holders)
        self.waited = waited

    def __str__(self):
        return self.message


def replace(src, dst, temp=False, wait=None):
    """``os.replace(src, dst)``. On Windows a held file is waited for (``wait`` seconds, default ``WAIT``),
    then ``FileHeld``. ``temp``: ``src`` is this command's own temp file - removed when the replace finally
    fails, so no ``*.tmp`` is left beside the real file (a MOVE keeps its source: it is the user's file)."""
    if not WINDOWS:
        return os.replace(src, dst)
    return _retry(lambda: os.replace(src, dst), src, dst, temp, wait)


def remove(path, wait=None):
    """``os.remove(path)``, waiting for a held file on Windows as ``replace`` does."""
    if not WINDOWS:
        return os.remove(path)
    return _retry(lambda: os.remove(path), path, None, False, wait)


def _retry(op, src, dst, temp, wait):
    limit = WAIT if wait is None else wait
    start = time.monotonic()
    pause = _FIRST
    while True:
        try:
            return op()
        except PermissionError as exc:
            code = getattr(exc, "winerror", None)
            if code not in _HELD:
                raise
            blocked = _in_the_way(src, dst) if code == 5 else None
            waited = time.monotonic() - start
            if blocked or waited >= limit:
                if temp:
                    try:
                        os.remove(src)
                    except OSError:
                        pass
                raise _stopped(src, dst, code, temp, blocked, waited) from exc
            time.sleep(max(0.0, min(pause, limit - waited)))
            pause = min(pause * 2, _CAP)


def _in_the_way(src, dst):
    """A WinError 5 that no waiting frees: a folder where the file should go, or a read-only file."""
    try:
        if dst is not None and os.path.isdir(dst):
            return "folder"
        target = dst if dst is not None and os.path.exists(dst) else src
        if os.path.isfile(target) and not os.access(target, os.W_OK):
            return "read-only"
    except OSError:
        pass
    return None


def _stopped(src, dst, code, temp, blocked, waited):
    if blocked == "folder":
        return FileHeld("🔴 %s is a folder, so krokai cannot put a file there. Nothing was changed. Move or "
                        "rename that folder, then run the same command again." % dst, dst, (), waited)
    if blocked == "read-only":
        p = dst if dst is not None and os.path.exists(dst) else src
        return FileHeld("🔴 %s is marked read-only, so Windows does not let krokai %s it. Nothing was "
                        "changed. Clear its «Read-only» box (right-click -> Properties), then run the same "
                        "command again." % (p, "replace" if dst is not None else "delete"), p, (), waited)
    # WinError 32: the SOURCE is held (a handle without delete sharing); 5: the target, or a file inside
    # the folder being moved.
    held = src if code == 32 or dst is None or not os.path.exists(dst) else dst
    names = holders(held) if os.path.isfile(held) else []
    if names:
        who = "held by " + ", ".join(names)
    elif os.path.isdir(held):
        who = "a file inside it is open in another program"
    else:
        who = _UNNAMED
    if dst is None:
        what, mine, after = "delete %s" % src, src, "The file is still there."
    elif temp:
        what, mine, after = "replace %s" % dst, dst, "That file is unchanged - nothing was written."
    else:
        what, mine, after = "move %s to %s" % (src, dst), src, "It is still where it was."
    it = "it" if held == mine else ("krokai's new copy %s" % held if held == src else held)
    return FileHeld("🔴 Windows did not let krokai %s: another program kept %s open for %.0f s (%s). %s "
                    "Close it there, or wait a moment, then run the same command again."
                    % (what, it, waited, who, after), held, names, waited)


def holders(path):
    """The programs Windows' Restart Manager says have ``path`` open, as «App (pid N)»; [] when it names
    none or cannot be asked (not Windows, no ctypes, an API error). Read-only: it asks, it closes nothing."""
    if os.name != "nt":
        return []
    try:
        import ctypes
        from ctypes import wintypes as w
    except ImportError:
        return []

    class Uniq(ctypes.Structure):
        _fields_ = [("pid", w.DWORD), ("started", w.FILETIME)]

    class Info(ctypes.Structure):            # RM_PROCESS_INFO: CCH_RM_MAX_APP_NAME 255, CCH_RM_MAX_SVC_NAME 63
        _fields_ = [("proc", Uniq), ("app", w.WCHAR * 256), ("svc", w.WCHAR * 64), ("kind", ctypes.c_int),
                    ("status", w.ULONG), ("session", w.DWORD), ("restartable", w.BOOL)]

    try:
        rm = ctypes.WinDLL("rstrtmgr")
        rm.RmStartSession.argtypes = [ctypes.POINTER(w.DWORD), w.DWORD, w.LPWSTR]
        rm.RmRegisterResources.argtypes = [w.DWORD, w.UINT, ctypes.POINTER(w.LPCWSTR), w.UINT, ctypes.c_void_p,
                                           w.UINT, ctypes.c_void_p]
        rm.RmGetList.argtypes = [w.DWORD, ctypes.POINTER(w.UINT), ctypes.POINTER(w.UINT), ctypes.POINTER(Info),
                                 ctypes.POINTER(w.DWORD)]
        rm.RmEndSession.argtypes = [w.DWORD]
        for f in (rm.RmStartSession, rm.RmRegisterResources, rm.RmGetList, rm.RmEndSession):
            f.restype = w.DWORD
        session = w.DWORD()
        if rm.RmStartSession(ctypes.byref(session), 0, ctypes.create_unicode_buffer(33)):
            return []
        try:
            files = (w.LPCWSTR * 1)(os.path.abspath(path))
            if rm.RmRegisterResources(session, 1, files, 0, None, 0, None):
                return []
            need, got, why = w.UINT(0), w.UINT(0), w.DWORD(0)
            rc = rm.RmGetList(session, ctypes.byref(need), ctypes.byref(got), None, ctypes.byref(why))
            if rc not in (0, 234) or not need.value:            # 234 = ERROR_MORE_DATA: the list is waiting
                return []
            buf = (Info * need.value)()
            got = w.UINT(need.value)
            if rm.RmGetList(session, ctypes.byref(need), ctypes.byref(got), buf, ctypes.byref(why)):
                return []
            out = []
            for i in range(got.value):
                pid = buf[i].proc.pid
                name = buf[i].app or buf[i].svc or "a program"
                out.append("%s (pid %d)%s" % (name, pid, " - this krokai itself" if pid == os.getpid() else ""))
            return out
        finally:
            rm.RmEndSession(session)
    except Exception:                                                   # noqa: BLE001 - naming is a courtesy
        return []
