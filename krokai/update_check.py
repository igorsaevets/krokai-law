# -*- coding: utf-8 -*-
"""K114: state, as facts, that PyPI has a newer krokai - or that PyPI withdrew the one installed here.

WHY THIS EXISTS
---------------
Until K114 an installed krokai never learned that a release existed: the only code that asked PyPI was
`krokai upgrade`, which nobody runs unprompted. A user on 0.26.0 kept K049's lost quotations and K109's silent
pass of an unread .docx after 0.27.0 fixed both, and the assistant in a matter held no fact about versions at
all. Every release before this module needed the owner to tell each user by hand.

WHAT GOES OVER THE NETWORK - exactly this, and the README says the same words
---------------------------------------------------------------------------
At most once in 24 hours, one anonymous HTTPS GET of https://pypi.org/simple/krokai/ (PyPI's Index API, the
JSON form of PEP 691 - the page pip and uv read to install), with a User-Agent naming krokai and its version.
Nothing about the matter, the user or the machine is sent. Quotations are checked offline as before.

WHAT IT NEVER DOES
------------------
- It never updates anything: `krokai upgrade` does that when a human runs it. A version change changes verdicts
  (K049c changed which quotations are examined, K109 the exit codes), so taking one is the user's decision.
- A hook never touches the network: Claude's first answer waits for SessionStart hooks, so the hook reads only
  the cache this module writes.
- Nothing goes to stdout (scripts and CI parse it); the CLI prints at most one stderr line after a command,
  once in 24 hours for a given version. No text from the network reaches a user or an assistant: only version
  numbers, dates and yes / no are computed from the response (a `yanked` reason is network text - never shown).
- Off with KROKAI_UPDATE_CHECK=0, NO_UPDATE_NOTIFIER, DO_NOT_TRACK=1, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC
  (a user who silenced Claude Code's own extras), and in CI. `selftest` turns it off for its whole run.

WHY THESE NUMBERS
-----------------
- A release is announced only after it has been on PyPI for 24 hours: 0.5.0 had to be withdrawn about 6 hours
  after it went public (E-1009), and a notice sent in that window would have sent users to the bad build.
  A withdrawn (yanked) INSTALLED version is stated at once.
- The request runs in a daemon thread and the command waits at most 3 seconds for it at its end: urllib's
  timeout does not bound a DNS lookup on an offline machine. The ATTEMPT is recorded before the request, so an
  offline machine pays that wait at most once a day.
- The Index API, not `/pypi/krokai/json`: PyPI's own JSON API page marks that response's `releases` key
  deprecated («projects should shift to using the Index API»), and one Index response carries every version,
  its files' upload times and their yank state (measured 2026-11-29: 39 KB against 94 KB).
"""
from __future__ import annotations

import datetime
import gzip
import io
import json
import os
import re
import sys
import threading
import time
import urllib.request

from . import __version__, held

__all__ = ["INDEX_URL", "switched_off", "state_path", "read_state", "refresh", "facts_from_index",
           "notice", "start", "finish", "session_facts", "doctor_lines", "remember_upgrade"]

INDEX_URL = "https://pypi.org/simple/krokai/"
ACCEPT = "application/vnd.pypi.simple.v1+json"
CHECK_EVERY = 24 * 3600            # seconds between two requests (counted from the ATTEMPT)
SOAK = 24 * 3600                   # a release is announced this long after its first upload
SHOW_EVERY = 24 * 3600             # the CLI line repeats for one version at most this often
JOIN_SECONDS = 3.0                 # the longest a command waits for the request at its end
MAX_BYTES = 4 * 1024 * 1024        # a response larger than this is not PyPI's page for one project
STATE_NAME = "update-check.json"
STATUSES = ("active", "archived", "quarantined", "deprecated")      # PEP 792's words; anything else -> unknown
QUIET_COMMANDS = ("selftest", "upgrade", "doctor")                  # these print their own facts, or none
_RELEASE_RE = re.compile(r"^\d+(?:\.\d+)*$")


# ----------------------------------------------------------------------------------------- switches
def switched_off(env=None):
    """The name of the switch that turns the check off, or '' when it is on. Checked before any request
    and before any line is printed, so a switch also silences what an earlier run cached."""
    env = os.environ if env is None else env
    v = (env.get("KROKAI_UPDATE_CHECK") or "").strip().lower()
    if v in ("0", "false", "no", "off"):
        return "KROKAI_UPDATE_CHECK=%s" % env.get("KROKAI_UPDATE_CHECK").strip()
    if env.get("NO_UPDATE_NOTIFIER"):
        return "NO_UPDATE_NOTIFIER"
    if (env.get("DO_NOT_TRACK") or "").strip().lower() not in ("", "0", "false"):
        return "DO_NOT_TRACK"
    if env.get("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"):
        return "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"
    for name in ("CI", "CONTINUOUS_INTEGRATION", "GITHUB_ACTIONS"):
        if (env.get(name) or "").strip().lower() not in ("", "0", "false"):
            return name
    return ""


# ------------------------------------------------------------------------------------------- state
def state_dir(env=None):
    """Outside every matter: a matter is client material and gets synced and shared. KROKAI_STATE_DIR
    overrides (tests, E-202); otherwise the user's cache folder, as pip keeps its own version check."""
    env = os.environ if env is None else env
    if env.get("KROKAI_STATE_DIR"):
        return env["KROKAI_STATE_DIR"]
    home = os.path.expanduser("~")
    if os.name == "nt":
        return os.path.join(env.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local"), "krokai")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Caches", "krokai")
    return os.path.join(env.get("XDG_CACHE_HOME") or os.path.join(home, ".cache"), "krokai")


def state_path(env=None):
    return os.path.join(state_dir(env), STATE_NAME)


def read_state(path=None):
    try:
        with io.open(path or state_path(), encoding="utf-8") as fh:
            st = json.load(fh)
        return st if isinstance(st, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_state(st, path=None):
    """Atomic: a temp file per process, then os.replace. A failed write is ignored - the check is a
    convenience, and Windows refuses a replace while another process holds the file (E-245). K107c: a
    held file is waited for half a second at most - a convenience never holds a command up longer."""
    path = path or state_path()
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(st, fh, sort_keys=True, indent=1)
        held.replace(tmp, path, wait=0.5)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass


# --------------------------------------------------------------------------------- the PyPI facts
def _vkey(v):
    """A comparable key for a plain release number (0.27.0), or None. A pre-release, a post-release or a
    local build never parses, so it is never announced and never compared."""
    if not isinstance(v, str) or not _RELEASE_RE.match(v):
        return None
    t = [int(x) for x in v.split(".")]
    while len(t) > 1 and t[-1] == 0:
        t.pop()
    return tuple(t)


def _version_of(filename):
    name = filename or ""
    if name.endswith(".whl"):
        parts = name[:-4].split("-")
        return parts[1] if len(parts) >= 5 else None
    for ext in (".tar.gz", ".zip"):
        if name.endswith(ext):
            base = name[:-len(ext)]
            return base.rsplit("-", 1)[1] if "-" in base else None
    return None


def _epoch(iso):
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (AttributeError, TypeError, ValueError):
        return None


def facts_from_index(doc):
    """From one Index API response: {latest, latest_uploaded, yanked, status}. Only computed values - version
    numbers, a time, a list of versions, one word from a fixed vocabulary - ever leave this function.

    latest = the highest plain release that still has a file PyPI has not withdrawn (pip installs no
    withdrawn file unless pinned, PEP 592); a version is withdrawn when every file it has is yanked."""
    files = {}
    for f in (doc or {}).get("files") or []:
        if not isinstance(f, dict):
            continue
        v = _version_of(f.get("filename"))
        if v:
            files.setdefault(v, []).append(f)
    yanked = sorted((v for v, fs in files.items() if fs and all(bool(x.get("yanked")) for x in fs)),
                    key=lambda v: _vkey(v) or (0,))
    live = [v for v in files if v not in yanked and _vkey(v) is not None]
    latest = max(live, key=_vkey) if live else None
    up = None
    if latest:
        times = [t for t in (_epoch(x.get("upload-time")) for x in files[latest]) if t is not None]
        up = min(times) if times else None
    raw = (doc or {}).get("project-status")
    status = raw.get("status") if isinstance(raw, dict) else None
    if status is not None and status not in STATUSES:
        status = "unknown"
    return {"latest": latest, "latest_uploaded": up, "yanked": yanked, "status": status}


def fetch_index(timeout=10):
    req = urllib.request.Request(INDEX_URL, headers={
        "Accept": ACCEPT, "Accept-Encoding": "gzip",
        "User-Agent": "krokai/%s (daily version check)" % __version__})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read(MAX_BYTES + 1)
        enc = (r.headers.get("Content-Encoding") or "").lower()
    if len(raw) > MAX_BYTES:
        raise ValueError("response larger than %d bytes" % MAX_BYTES)
    if enc == "gzip":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def refresh(path=None, now=None, fetch=None):
    """Ask PyPI once and record the facts. The ATTEMPT is written first, so a machine that cannot reach PyPI
    tries again only after CHECK_EVERY. A failure is recorded as its class name - never its text."""
    path = path or state_path()
    now = time.time() if now is None else now
    st = read_state(path)
    st["attempted_at"] = now
    _write_state(st, path)
    try:
        facts = facts_from_index((fetch or fetch_index)())
    except Exception as exc:                                    # every failure is silent here
        st = read_state(path) or st
        st["error"] = type(exc).__name__
        _write_state(st, path)
        return st
    st = read_state(path) or st
    st.update(facts)
    st["checked_at"] = now
    st["error"] = ""
    seen = st.get("first_seen") if isinstance(st.get("first_seen"), dict) else {}
    if facts["latest"]:
        st["first_seen"] = {facts["latest"]: seen.get(facts["latest"], now)}
    _write_state(st, path)
    return st


def due(st, now=None):
    now = time.time() if now is None else now
    try:
        last = float(st.get("attempted_at") or 0)
    except (TypeError, ValueError):
        last = 0
    return last > now or now - last >= CHECK_EVERY


# -------------------------------------------------------------------------------------- the notice
def _day(ts):
    return time.strftime("%Y-%m-%d", time.gmtime(ts))


def notice(st, installed=None, now=None):
    """What to state, as [(kind, version, human line)] - kind "yanked" or "newer" - or []. Pure."""
    installed = __version__ if installed is None else installed
    now = time.time() if now is None else now
    out, iv = [], _vkey(installed)
    latest = st.get("latest")
    lv = _vkey(latest)
    is_yanked = installed in (st.get("yanked") or [])
    if is_yanked:
        cur = (" %s is PyPI's current release." % latest) if lv and latest != installed else ""
        out.append(("yanked", installed, "PyPI has withdrawn (yanked) krokai %s, the version installed here.%s "
                    "`krokai upgrade` updates this install." % (installed, cur)))
    if iv and lv and lv > iv and not is_yanked and st.get("status") in (None, "active"):
        up = st.get("latest_uploaded")
        if not isinstance(up, (int, float)):
            seen = st.get("first_seen") if isinstance(st.get("first_seen"), dict) else {}
            up = seen.get(latest)
        if isinstance(up, (int, float)) and now - up >= SOAK:
            out.append(("newer", latest, "krokai %s is on PyPI since %s; this install is %s. `krokai upgrade` "
                        "updates it - then re-run `krokai check`: verdicts can change between versions."
                        % (latest, _day(up), installed)))
    return out


def _eligible(a):
    return (getattr(a, "cmd", None) not in QUIET_COMMANDS and not getattr(a, "json", False))


def start(a, env=None, now=None, path=None, fetch=None):
    """Called by `cli.main` before the command runs. Returns a handle for `finish`, or None when the check
    is off or this command never prints the line. Starts the request only when one is due."""
    if not _eligible(a) or switched_off(env):
        return None
    path = path or state_path(env)
    h = {"path": path, "thread": None}
    if due(read_state(path), now):
        t = threading.Thread(target=refresh, kwargs={"path": path, "now": now, "fetch": fetch},
                             name="krokai-update-check", daemon=True)
        t.start()
        h["thread"] = t
    return h


def finish(h, stream=None, now=None, installed=None):
    """Called by `cli.main` after the command. Waits at most JOIN_SECONDS for a running request, then prints at
    most one line to stderr - once in SHOW_EVERY per (kind, version). Never raises."""
    if h is None:
        return
    try:
        t = h.get("thread")
        if t is not None:
            t.join(JOIN_SECONDS)
        now = time.time() if now is None else now
        st = read_state(h["path"])
        items = notice(st, installed=installed, now=now)
        if not items:
            return
        kind, ver, line = items[0]
        key = "%s:%s" % (kind, ver)
        shown = st.get("shown") if isinstance(st.get("shown"), dict) else {}
        last = shown.get(key)
        if isinstance(last, (int, float)) and 0 <= now - last < SHOW_EVERY:
            return
        print("krokai: " + line, file=stream or sys.stderr)
        st["shown"] = {key: now}
        _write_state(st, h["path"])
    except Exception:
        pass


# -------------------------------------------------------------------------- the hook and the doctor
def session_facts(env=None, now=None, installed=None):
    """For the SessionStart hook - the CACHE only, never the network. Returns (context lines, human line or
    ''). Nothing when the check is off or has never run."""
    if switched_off(env):
        return [], ""
    st = read_state(state_path(env))
    installed = __version__ if installed is None else installed
    checked = st.get("checked_at")
    if not isinstance(checked, (int, float)) or not st.get("latest"):
        return [], ""
    items = notice(st, installed=installed, now=now)
    ctx = ["- krokai versions (from the daily PyPI check, last answered %s): installed %s; PyPI's current "
           "release %s%s. Updating is the user's decision: `krokai upgrade` updates this install and this "
           "matter's assistant block, and verdicts can change between versions - a round graded by another "
           "version is not comparable line by line." % (
               _day(checked), installed, st["latest"],
               "; PyPI has withdrawn %s" % installed if installed in (st.get("yanked") or []) else "")]
    return ctx, ("krokai: " + items[0][2]) if items else ""


def doctor_lines(env=None, now=None, installed=None):
    """`doctor`'s block: the switch, the last answer, what PyPI said, where the cache is."""
    installed = __version__ if installed is None else installed
    off = switched_off(env)
    path = state_path(env)
    st = read_state(path)
    out = ["update check: %s" % ("OFF (%s)" % off if off else
                                 "on - at most one GET a day of %s; never from a hook" % INDEX_URL)]
    checked, tried = st.get("checked_at"), st.get("attempted_at")
    if isinstance(checked, (int, float)):
        out.append("   last answer: %s UTC - PyPI's current release %s%s" % (
            time.strftime("%Y-%m-%d %H:%M", time.gmtime(checked)), st.get("latest") or "none",
            "" if st.get("status") in (None, "active") else ", project status: %s" % st.get("status")))
    else:
        out.append("   last answer: never")
    if st.get("error") and isinstance(tried, (int, float)):
        out.append("   last attempt %s UTC failed: %s (proxy, TLS or offline; nothing else is affected)"
                   % (time.strftime("%Y-%m-%d %H:%M", time.gmtime(tried)), st["error"]))
    # K115: with a switch set, the facts above stay (the user asked `doctor` for the state) but the NOTICE does
    # not - `switched_off` promises that a switch also silences what an earlier run cached, and the K115 release
    # check found `doctor` alone still printing «… is on PyPI since …; `krokai upgrade` updates it» under OFF.
    # Nor the «not announced yet» line: under a switch nothing is announced, whatever the age of the release.
    items = [] if off else notice(st, installed=installed, now=now)
    if items:
        out += ["   " + ln for _k, _v, ln in items]
    elif not off and st.get("latest") and _vkey(st.get("latest")) and _vkey(installed):
        out.append("   this install (%s): %s" % (installed, "current" if _vkey(installed) >= _vkey(st["latest"])
                                                  else "newer release not announced yet (24 h on PyPI first)"))
    out.append("   cache: %s" % path)
    return out


def remember_upgrade(path=None, fetch=None, now=None):
    """`krokai upgrade` asks PyPI anyway; record what it learned so the next command needs no request."""
    return refresh(path=path, now=now, fetch=fetch)
