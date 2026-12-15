"""K383 - the filing copy of a captured page: a PDF whose EVERY page shows the page's web address and the moment
krokai read it, made from the saved bytes, which never change (a derived file names its original's sha256, K374).

Why. The AAO decision `krokai capture` cites (DEC212023_01B2203, uscis.gov, page 4 - fetched OFFICIAL and checked by
`krokai quote` 2026-12-15) gave a web printout no weight because «the submitted printout does not identify the web
address of the document to permit verification of the claimed contents», and «The ... web address appears on a separate
letter, but not on the printout showing the constitution itself or its translation». A capture keeps the address and the
time in the evidence manifest - a separate record - and its saved .html, printed from disk, shows neither (measured
K383 with Chromium 149, Edge 159, Chrome 158): the browser's footer prints `file:///E:/...` and its header the moment of
PRINTING; and a page its scripts build (bbc.com) printed ONE page - «Application error: a client-side exception has
occurred» - when the saved copy ran them from disk.

What is made. A static copy of the saved page, decoded as the capture decoded it: every <script> removed, <noscript>
opened (what a browser shows with scripts off), a <meta http-equiv=refresh> removed, a Content-Security-Policy first
in <head> that loads nothing (no script, no style sheet, image or font from the web: they were not part of the capture
and would be today's), on page 1 a block with the address, the time read (UTC and the capturing computer's local time),
the saved page's sha256 and what the copy leaves out, and on EVERY page the address, the time and «page N of M» in the
top margin (CSS page-margin boxes, Chromium 131+). The machine's own Edge / Chrome / Chromium prints it (--print-to-pdf,
its own header and footer off, a throwaway profile, no host name resolves) and krokai keeps the PDF only when every
page's text shows the address. Without such a browser, or when it fails, the static copy itself is kept, to be printed
by hand. The bottom margin stays empty for the exhibit label (`krokai labels add`, bottom-right by default).

Rejected, measured (K383, `private/history/K375-capture-web-page.md` §9): a cover sheet - the AAO's «separate letter»
again; PyMuPDF's own HTML layout (Story) - on the saved Wikipedia page it stopped after 89 % of the words and ran to
400 pages, on MIT News it showed 53 %, where Chromium printed 94 % and 99.8 % (the rest the pages' own print styles
hide); `--blink-settings=scriptEnabled=false` - headless Chrome 158 then exits 0 and writes NO file, so scripts are
off by removal and the policy instead."""

from __future__ import annotations

import collections
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

from . import _pdfengine, capture, evidence, readers
from .display import clean

TIMEOUT = 120                      # seconds a browser may take to print one copy; then its whole process tree is killed
MARK = "Copy of a web page kept by krokai capture."     # opens the block on page 1; the PDF check looks for it
WORDS_LOW = 0.5                    # a copy showing fewer of the saved page's words than this gets a 🟡 line
HTML_TYPES = ("text/html", "application/xhtml+xml")
# a static copy: nothing loads - scripts, frames, objects, forms, remote styles, images, fonts; inline styles and data:
# images are the saved page's own bytes and stay
CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; form-action 'none'; "
       "base-uri 'none'")
_COMMENT_OR = r"<!--.*?(?:-->|\Z)|"
_SCRIPT = re.compile(r"<script(?=[\s/>])[^>]*>.*?(?:</script\s*>|\Z)", re.I | re.S)
_NOSCRIPT = re.compile(r"</?noscript(?=[\s/>])[^>]*>", re.I)
_REFRESH = re.compile(r"<meta(?=[\s/])[^>]*http-equiv\s*=\s*[\"']?\s*refresh[^>]*>", re.I)
_WORD = re.compile(r"\w+", re.U)
_WS = re.compile(r"\s+")


def _css(s):
    """A CSS string literal: a backslash, a quote or a line break in a server's address cannot end it early, and a «<»
    cannot close the <style> element it stands in («</style><script>» in an address)."""
    s = "".join(ch for ch in str(s) if ch == "\n" or ord(ch) >= 32)
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\A ").replace("<", "\\3C ")


def _tag_end(text, name):
    """End of the first <name ...> tag outside a comment, or None (an <html> inside an old IE comment is no tag)."""
    for m in re.finditer(_COMMENT_OR + r"<%s(?=[\s/>])[^>]*>" % name, text, re.I | re.S):
        if not m.group(0).startswith("<!--"):
            return m.end()
    return None


def _close_at(text, name):
    for m in re.finditer(_COMMENT_OR + r"</%s\s*>" % name, text, re.I | re.S):
        if not m.group(0).startswith("<!--"):
            return m.start()
    return None


def times(entry):
    """(«2026-12-15 15:29:42 UTC», «2026-12-15 07:29:42 (UTC-08:00)») from the capture's record - the moment the last
    byte arrived, never the moment of printing."""
    utc = str(entry.get("captured_at") or entry.get("at") or "")
    loc = str(entry.get("captured_local") or "")
    u = utc.replace("T", " ").replace("Z", " UTC") if utc else "unknown"
    m = re.match(r"(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)(?:\.\d+)?([+-]\d\d:\d\d|Z)?$", loc)
    if m:
        off = m.group(3) or ""
        loc = "%s %s (UTC%s)" % (m.group(1), m.group(2), "" if off in ("", "Z", "+00:00") else off)
    return u, loc                       # «» for a capture made before K375d recorded the local time


def static_copy(text, entry):
    """The saved page's markup as a static document with the address and the time on it (the module docstring)."""
    url = entry.get("final_url") or entry.get("url") or ""
    asked = entry.get("url") if entry.get("url") and entry.get("url") != url else ""
    utc, loc = times(entry)
    # each removal leaves a space: removed, «<scr<script></script>ipt>» would join into a <script> tag the page
    # never had (the tokenizer reads «<scr<script>» as one tag named «scr<script» - no script)
    body = _SCRIPT.sub(" ", text)
    body = _NOSCRIPT.sub(" ", body)
    body = _REFRESH.sub(" ", body)
    policy = '<meta http-equiv="Content-Security-Policy" content="%s">' % CSP
    font = "font: 8pt/1.25 Arial, Helvetica, sans-serif; color: #000; vertical-align: bottom;"
    style = ("<style>@page { size: letter; margin: 18mm 12mm 16mm 12mm; "
             "@top-left { content: %s; %s overflow-wrap: anywhere; width: 66%%; } "
             "@top-right { content: %s \" \\B7  page \" counter(page) \" of \" counter(pages); %s text-align: right; } "
             "}</style>" % (_css("Web address: " + url), font, _css("Read " + utc + (" \u00b7 " + loc if loc else "")),
                            font))
    when = ("%s - %s local time, by the capturing computer's clock" % (html.escape(utc), html.escape(loc)) if loc
            else "%s by the capturing computer's clock (its local time was not recorded)" % html.escape(utc))
    e = html.escape
    # inline and !important: the page's own rules lose to it, and above any element the page positions over the top
    # (bbc.com's menu button covered two digits of the time - seen on the printed page 1, K383)
    imp = ("display:block;position:relative;z-index:2147483647;visibility:visible;opacity:1;transform:none;"
           "float:none;width:auto;max-width:none;height:auto;border:1px solid #000;padding:6px 8px;"
           "margin:0 0 10px 0;background:#fff;color:#000;font:9pt/1.35 Arial,Helvetica,sans-serif;text-align:left")
    block = ('<div style="%s">%s Web address: %s%s. Read %s. sha256 of the saved page: %s. Its scripts are removed '
             'and nothing is loaded from the web: images and style sheets were not part of the capture.</div>'
             % (";".join(d + " !important" for d in imp.split(";")), e(MARK), e(url),
                " (asked for %s; the server redirected)" % e(asked) if asked else "", when,
                e(str(entry.get("sha256") or ""))))
    at = _tag_end(body, "head")
    if at is None:
        at = _tag_end(body, "html")
    if at is None:
        m = re.match(r"\s*(?:<!doctype[^>]*>)?", body, re.I)
        at = m.end() if m else 0
    body = body[:at] + policy + body[at:]
    end = _close_at(body, "head")
    end = end if end is not None else at + len(policy)
    body = body[:end] + style + body[end:]
    start = _tag_end(body, "body")
    start = start if start is not None else end + len(style)
    return body[:start] + block + body[start:]


def find_browser(env=None):
    """(path, note): a Chromium-family browser on this machine - `KROKAI_BROWSER` first, then Edge / Chrome / Chromium
    where their installers put them, then the PATH. (None, why) when there is none."""
    env = os.environ if env is None else env
    own = env.get("KROKAI_BROWSER")
    if own:
        return (own, "KROKAI_BROWSER") if os.path.isfile(own) else (None, "KROKAI_BROWSER names no file: %s" % own)
    cands = []
    if sys.platform.startswith("win"):
        for base in (env.get("ProgramFiles(x86)"), env.get("ProgramFiles"), env.get("LOCALAPPDATA")):
            if base:
                cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(base, "Chromium", "Application", "chrome.exe")]
    elif sys.platform == "darwin":
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                  "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for p in cands:
        if os.path.isfile(p):
            return p, ""
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
                 "microsoft-edge-stable", "msedge", "chrome"):
        p = shutil.which(name)
        if p:
            return p, ""
    return None, "no Edge, Chrome or Chromium found (or set KROKAI_BROWSER to one)"


def command(browser, copy_path, pdf_path, profile):
    """The browser's command line: headless, its own header and footer off (they print the file's local path and the
    moment of printing), a throwaway profile, no extension, no host name resolves - the copy's policy already loads
    nothing. No `--blink-settings=scriptEnabled=false`: with it headless Chrome 158 exits 0 and writes no file
    (measured K383)."""
    return [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf=" + pdf_path,
            "--user-data-dir=" + profile, "--no-first-run", "--no-default-browser-check", "--disable-extensions",
            "--disable-background-networking", "--disable-sync", "--host-resolver-rules=MAP * ~NOTFOUND",
            _as_uri(copy_path)]


def _as_uri(path):
    import pathlib
    return pathlib.Path(os.path.abspath(path)).as_uri()


def _run(cmd, timeout):
    """(returncode, the end of stderr, timed out) - on timeout the browser's whole process tree is killed."""
    kw = {"stdout": subprocess.DEVNULL, "stderr": subprocess.PIPE, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kw["start_new_session"] = True
    try:
        p = subprocess.Popen(cmd, **kw)
    except OSError as exc:              # a browser path that does not start: the static copy is kept, with the reason
        return None, "could not start it: %s" % exc, False
    try:
        _out, err = p.communicate(timeout=timeout)
        return p.returncode, (err or b"").decode("utf-8", "replace")[-400:], False
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            import signal
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
        p.communicate()
        return None, "", True


def _words(text):
    return collections.Counter(w.casefold() for w in _WORD.findall(text or ""))


def verify(pdf_path, url, page_text):
    """What the PDF shows, read back by PyMuPDF: pages, the pages whose text holds the address, whether page 1 opens
    with the block, the share of the saved page's words it shows, the program that wrote it. None without PyMuPDF."""
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return None
    doc = fitz.open(pdf_path)
    try:
        key = _WS.sub("", "Web address: " + url)
        texts = [pg.get_text() for pg in doc]
        meta = doc.metadata or {}
    finally:
        doc.close()
    a, b = _words(page_text), _words("".join(texts))
    total = sum(a.values())
    return {"pages": len(texts), "missing": [i + 1 for i, t in enumerate(texts) if key not in _WS.sub("", t)],
            "mark": bool(texts) and _WS.sub("", MARK) in _WS.sub("", texts[0]),
            "words": round(sum(min(c, b[w]) for w, c in a.items()) / total, 3) if total else None,
            "renderer": " ".join(x for x in (meta.get("creator"), meta.get("producer")) if x)[:200] or None}


def make(cfg, entry, printer=print, find=None, run=None, timeout=TIMEOUT):
    """Make and record the filing copy of one capture (`entry`: its manifest line). 0 = a PDF with the address on
    every page, checked; 4 = a copy kept that krokai could not check, or the static copy to print by hand; 1 = none."""
    root = cfg.root
    if entry.get("event") != "add" or entry.get("origin") != evidence.CAPTURE:
        printer("🔴 %s - not a page `krokai capture` kept: a filing copy is made of a capture" % entry.get("path"))
        return 1
    src = evidence.absp(entry["path"], root)
    if not os.path.isfile(src) or evidence.sha256_file(src) != entry.get("sha256"):
        printer("🔴 %s - not as captured (sha256 differs or the file is gone): a filing copy is made of the bytes the "
                "record holds" % entry["path"])
        return 1
    ctype = str(entry.get("content_type") or "")
    if ctype.split(";")[0].strip().lower() not in HTML_TYPES:
        printer("🔴 %s - a filing copy is made of an HTML page; this capture is «%s» (a captured PDF carries no "
                "address of its own: not built yet)" % (entry["path"], clean(ctype, 80) or "no Content-Type"))
        return 1
    with open(src, "rb") as f:
        data = f.read()
    copy = static_copy(capture._decode(data, ctype), entry)
    url = entry.get("final_url") or entry.get("url") or ""
    work = tempfile.mkdtemp(prefix="krokai-filing-")
    try:
        cp = os.path.join(work, "copy.html")
        with open(cp, "w", encoding="utf-8-sig", newline="\n") as f:      # the BOM decides the encoding (WHATWG 1)
            f.write(copy)
        browser, note = (find or find_browser)()
        why, pdf, checked = note, None, None
        if browser:
            pdf, profile = os.path.join(work, "copy.pdf"), os.path.join(work, "profile")
            rc, err, late = (run or _run)(command(browser, cp, pdf, profile), timeout)
            if late:
                why, pdf = "the browser did not finish in %d s" % timeout, None
            elif not os.path.isfile(pdf) or os.path.getsize(pdf) == 0:
                why, pdf = "the browser wrote no PDF (exit %s%s)" % (rc, ": " + clean(err.strip()[-200:], 200)
                                                                    if err.strip() else ""), None
            else:
                checked = verify(pdf, url, str(readers.read_any(src) or ""))
                if checked and (checked["missing"] or not checked["mark"] or not checked["pages"]):
                    why = ("the browser printed the address on %d of %d page(s)%s - a browser older than Chromium 131 "
                           "prints no page margins" % (checked["pages"] - len(checked["missing"]), checked["pages"],
                                                       "" if checked["mark"] else " and page 1 lacks the block"))
                    pdf, checked = None, None
        return _keep(cfg, entry, src, pdf or cp, "pdf" if pdf else "html", checked, why, printer)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _keep(cfg, entry, src, made, fmt, checked, why, printer):
    root = cfg.root
    stem = os.path.splitext(os.path.basename(src))[0]
    dest = capture._reserve(os.path.dirname(src), stem + ".filing." + fmt)
    try:
        shutil.copyfile(made, dest)
        st = os.stat(dest)
        ev = {"event": "derive", "path": evidence.rel(dest, root), "sha256": evidence.sha256_file(dest),
              "size": st.st_size, "mtime_ns": st.st_mtime_ns, "kind": evidence.FILING, "of": entry["sha256"],
              "of_path": entry["path"], "language": None, "at": evidence._now(), "by": evidence._by(),
              "address": entry.get("final_url") or entry.get("url"), "read_at": entry.get("captured_at"),
              "read_local": entry.get("captured_local"), "format": fmt,
              "renderer": (checked or {}).get("renderer"), "pages": (checked or {}).get("pages"),
              "words_shown": (checked or {}).get("words"), "checked": bool(checked)}
        evidence.append(root, [ev])
    except BaseException as exc:            # nothing written stays without its line (K375c, B8)
        capture._drop(printer, dest)
        if not isinstance(exc, Exception):
            raise
        printer("🔴 no filing copy - it could not be recorded (%s: %s); the file was removed"
                % (type(exc).__name__, str(exc)[:200]))
        return 1
    if fmt == "pdf" and checked:
        printer("✅ filing copy: %s - %d page(s), the web address and the time read on every page (checked)"
                % (ev["path"], checked["pages"]))
        if checked["words"] is not None:
            printer("   %s it shows %d%% of the words krokai reads in the saved page - the rest the page's own styles "
                    "hide in print%s" % ("🟡" if checked["words"] < WORDS_LOW else "  ", round(100 * checked["words"]),
                                         "; compare it with the page before filing" if checked["words"] < WORDS_LOW
                                         else ""))
        printer("   file THIS copy: a printout of the saved .html shows the file's own path and the moment of printing,"
                " not the web address (the AAO gave such a printout no weight - DEC212023_01B2203)")
        return 0
    if fmt == "pdf":
        printer("🟡 filing copy: %s - NOT checked: PyMuPDF is not installed, so krokai could not read the address back "
                "from its pages (pip install \"krokai[pdf]\")" % ev["path"])
        return 4
    printer("🟡 filing copy: %s - the static copy, no PDF (%s). Print it from Chrome or Edge with «Headers and "
            "footers» OFF: a browser's own footer prints the file's path, its header the moment of printing; the copy "
            "carries the web address and the time itself (on every page in Chromium 131+, on page 1 elsewhere)"
            % (ev["path"], why or "no browser"))
    return 4


def make_for_path(cfg, path, printer=print, find=None, run=None):
    """`krokai capture --filing-copy <saved page>`: the filing copy of a page captured before."""
    _live, entry, bad = evidence._live_at(cfg, path)
    if bad:
        printer("🔴 the evidence manifest has %d damaged line(s) (`krokai evidence` names them) - repair them first"
                % len(bad))
        return 1
    if entry is None:
        printer("🔴 %s - not in the evidence record: `krokai capture` records each page it keeps" % path)
        return 1
    return make(cfg, entry, printer=printer, find=find, run=run)
