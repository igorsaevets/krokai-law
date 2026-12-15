"""K383 - the filing copy of a captured page: a PDF whose EVERY page shows the page's web address and the moment
krokai read it, made from the saved bytes, which never change (a derived file names its original's sha256, K374).

Why. The AAO decision `krokai capture` cites (DEC212023_01B2203, uscis.gov, page 4 - fetched OFFICIAL and checked by
`krokai quote` 2026-12-15) gave a web printout no weight because «the submitted printout does not identify the web
address of the document to permit verification of the claimed contents», and «The ... web address appears on a separate
letter, but not on the printout showing the constitution itself or its translation». A capture keeps the address and the
time in the evidence manifest - a separate record - and its saved .html, printed from disk, shows neither (measured
K383 with Chromium 149, Edge 159, Chrome 158): the browser's footer prints `file:///...` and its header the moment of
PRINTING; and a page its scripts build (bbc.com) printed ONE page - «Application error: a client-side exception has
occurred» - when the saved copy ran them from disk.

What is made. A static copy of the saved page, decoded as the capture decoded it: every <script> removed, <noscript>
opened (what a browser shows with scripts off), a <meta http-equiv=refresh> removed, a Content-Security-Policy first
in <head> that loads nothing (no script, no style sheet, image or font from the web: they were not part of the capture
and would be today's), on page 1 a block with the address, the time read (UTC and the capturing computer's local time),
the saved page's sha256 and what the copy leaves out, and on EVERY page the address, the time and «page N of M» in the
top margin (CSS page-margin boxes, Chromium 131+). The machine's own Edge / Chrome / Chromium prints it (--print-to-pdf,
its own header and footer off, a throwaway profile, no host name resolves) and krokai keeps the PDF only when what a
reader SEES holds, read back from it: every page shows the address and «<time read> · page N of M» for its own number,
its margins hold nothing else (every other margin box is turned off), and a render shows ink where that text and page
1's block stand (K383c). Without such a browser, or when it fails, the static copy itself is kept, to be printed
by hand. The bottom margin stays empty for the exhibit label (`krokai labels add`, bottom-right by default).

Rejected, measured (K383): a cover sheet - the AAO's «separate letter»
again; PyMuPDF's own HTML layout (Story) - on the saved Wikipedia page it stopped after 89 % of the words and ran to
400 pages, on MIT News it showed 53 %, where Chromium printed 94 % and 99.8 % (the rest the pages' own print styles
hide); `--blink-settings=scriptEnabled=false` - headless Chrome 158 then exits 0 and writes NO file, so scripts are
off by removal and the policy instead."""

from __future__ import annotations

import collections
import html
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import unicodedata

from . import _pdfengine, capture, evidence, readers
from .display import clean

TIMEOUT = 120                      # seconds a browser may take to print one copy; then its whole process tree is killed
MARK = "Copy of a web page kept by krokai capture."     # opens the block on page 1; the PDF check looks for it
WORDS_LOW = 0.9                    # a copy showing fewer of the saved page's words than this gets a 🟡 line (K383b:
#                                    BBC's 77 % - its print styles hide the menus - is worth a look before filing)
HTML_TYPES = ("text/html", "application/xhtml+xml")
# a static copy: nothing loads - scripts, frames, objects, forms, remote styles, images, fonts; inline styles and data:
# images are the saved page's own bytes and stay
CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; form-action 'none'; "
       "base-uri 'none'")
# a comment as the tokenizer ends one - «<!-->» and «--!>» close it too (capture._SKIP reads it the same way)
_COMMENT = r"<!--(?:-?>|.*?(?:--!?>|\Z))"
_COMMENT_OR = _COMMENT + "|"
# K383b: an end tag may carry attributes («</script foo>» ends the script - the old pattern ate the text after it)
_SCRIPT = re.compile(r"<script(?=[\s/>])[^>]*>.*?(?:</script(?=[\s/>])[^>]*>|\Z)", re.I | re.S)
_NOSCRIPT = re.compile(r"</?noscript(?=[\s/>])[^>]*>", re.I)
# what may stand before the page's first element without opening its body: white space, comments, a doctype, a bogus
# comment (`<?xml ...?>`) - the policy goes right after it, so it is the first child of <head> whatever follows
_LEAD = re.compile(r"(?:\s+|" + _COMMENT + r"|<![^>]*>|<\?[^>]*>)*", re.I | re.S)
_META = re.compile(r"<meta(?=[\t\n\f\r />])", re.I)
_BODY = re.compile(_COMMENT_OR + r"<body(?=[\t\n\f\r />])", re.I | re.S)
DROP_EQUIV = ("refresh", "content-security-policy")      # a navigation away, a policy that could block the margins
_TAB = "\t\n\f\r "
_WORD = re.compile(r"\w+", re.U)
_WS = re.compile(r"\s+")
# K383c: what a READER sees, read back from the printed PDF - not only its text. Measured on Edge 159 (K383c, crafted
# pages): a page's own `@page { @bottom-left { content: "Web address: ... Read 1999-01-01 ..." } }` printed a second
# address and time on every page and the text check passed; a later fixed white layer covered the page-1 block (0 dark
# pixels where its text stood) and the check passed; and OCHY4GO's PDF whose only text was 1 pt white passed too. So the
# copy's margins (its @page margins below) must hold krokai's two lines and nothing else, and krokai's own text must
# show ink where the text layer says it stands. (The page's own later !important @page rules - colour, size, content,
# margin, even `@page :first` - did NOT change krokai's two boxes on Edge 159: measured, not assumed for other builds.)
TOP_MM, BOTTOM_MM, SIDE_MM = 18, 16, 12
_PT = 72 / 25.4
INK = 128                          # a pixel darker than this (0-255 luma) is ink
DPI = 100                          # the render ink is counted on (labels.py's instrument)
# every page-margin box krokai does not print into: none may carry the page's own text (K383c, the forged line above)
OTHER_BOXES = ("top-left-corner", "top-center", "top-right-corner", "bottom-left-corner", "bottom-left",
               "bottom-center", "bottom-right", "bottom-right-corner", "left-top", "left-middle", "left-bottom",
               "right-top", "right-middle", "right-bottom")


def _css(s):
    """A CSS string literal: a backslash, a quote or a line break in a server's address cannot end it early, and a «<»
    cannot close the <style> element it stands in («</style><script>» in an address)."""
    s = "".join(ch for ch in str(s) if ch == "\n" or ord(ch) >= 32)
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\A ").replace("<", "\\3C ")


def _tag_at(text, i):
    """(attributes, end) of the start tag whose name ends at `i`, read the way the HTML tokenizer reads it (WHATWG
    13.2.5.32-40): a quoted value may hold «>», a name may hold a quote or begin with «=», a name or a value is never
    cut at a character the tokenizer keeps, the first of a repeated name counts, a value's character references are
    decoded; (None, len) for a tag the file ends inside - the tokenizer drops it. K383b: the old pattern `[^>]*` let
    `<meta content="a>b" http-equiv=refresh>` and `http-equiv="&#114;efresh"` through (MCSPARK13, GROKBUILD), and the
    headless print then wrote NO file (measured, Edge 159)."""
    attrs, n = {}, len(text)
    while True:
        while i < n and (text[i] in _TAB or text[i] == "/"):
            i += 1
        if i >= n:
            return None, n
        if text[i] == ">":
            return attrs, i + 1
        j = i + 1                                   # the first character is the name's, even «=» (a parse error)
        while j < n and text[j] not in _TAB and text[j] not in "/>=":
            j += 1
        name, i = text[i:j].lower(), j
        while i < n and text[i] in _TAB:
            i += 1
        val = ""
        if i < n and text[i] == "=":
            i += 1
            while i < n and text[i] in _TAB:
                i += 1
            if i < n and text[i] in "\"'":
                k = text.find(text[i], i + 1)
                if k < 0:
                    return None, n
                val, i = text[i + 1:k], k + 1
            else:
                k = i
                while k < n and text[k] not in _TAB and text[k] != ">":
                    k += 1
                val, i = text[i:k], k
        attrs.setdefault(name, html.unescape(val))


def _drop_metas(text):
    """The markup without a <meta> whose http-equiv is a refresh (a navigation away from the saved bytes - the policy
    does not govern navigation) or a page's own Content-Security-Policy (it could block the copy's margins)."""
    out, last, pos = [], 0, 0
    while True:
        m = _META.search(text, pos)
        if not m:
            break
        attrs, end = _tag_at(text, m.end())
        if attrs is None:
            break
        if attrs.get("http-equiv", "").strip().lower() in DROP_EQUIV:
            out += [text[last:m.start()], " "]
            last = end
        pos = end
    return "".join(out) + text[last:]


def _body_at(text, pos):
    """End of the first <body ...> start tag at or after `pos`, outside a comment - None when there is none."""
    for m in _BODY.finditer(text, pos):
        if not m.group(0).startswith("<!--"):
            attrs, end = _tag_at(text, m.end())
            return end if attrs is not None else None
    return None


def _shown(url):
    """The address as the copy prints it: a control or format character (U+202E reverses what follows) as its UTF-8
    percent-escape, the way a browser's address bar shows one - never a reordered line (OCHY4GO)."""
    return "".join("".join("%%%02X" % b for b in ch.encode("utf-8"))
                   if unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp") else ch for ch in str(url or ""))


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


def read_line(utc, loc):
    """The top-right margin's words before «· page N of M»: the copy prints them, the check reads them back (K383c)."""
    return "Read " + utc + (" · " + loc if loc else "")


def static_copy(text, entry):
    """The saved page's markup as a static document with the address and the time on it (the module docstring)."""
    raw = entry.get("final_url") or entry.get("url") or ""
    url = _shown(raw)
    asked = _shown(entry.get("url")) if entry.get("url") and entry.get("url") != raw else ""
    utc, loc = times(entry)
    body = text[1:] if text.startswith("﻿") else text
    # each removal leaves a space: removed, «<scr<script></script>ipt>» would join into a <script> tag the page
    # never had (the tokenizer reads «<scr<script>» as one tag named «scr<script» - no script)
    body = _SCRIPT.sub(" ", body)
    body = _NOSCRIPT.sub(" ", body)
    body = _drop_metas(body)
    policy = '<meta http-equiv="Content-Security-Policy" content="%s">' % CSP
    # !important: a page's own @page rules (or a <noscript> style now opened) lose to the copy's margins (OCHY4GO)
    font = ("font: 8pt/1.25 Arial, Helvetica, sans-serif !important; color: #000 !important; "
            "vertical-align: bottom !important;")
    style = ("<style>@page { size: letter !important; margin: %dmm %dmm %dmm %dmm !important; "
             "@top-left { content: %s !important; %s overflow-wrap: anywhere !important; width: 66%% !important; } "
             "@top-right { content: %s \" \\B7  page \" counter(page) \" of \" counter(pages) !important; %s "
             "text-align: right !important; } %s "
             "}</style>" % (TOP_MM, SIDE_MM, BOTTOM_MM, SIDE_MM, _css("Web address: " + url), font,
                            _css(read_line(utc, loc)), font,
                            " ".join("@%s { content: none !important; }" % b for b in OTHER_BOXES)))
    when = ("%s - %s local time, by the capturing computer's clock" % (html.escape(utc), html.escape(loc)) if loc
            else "%s by the capturing computer's clock (its local time was not recorded)" % html.escape(utc))
    e = html.escape
    # inline and !important: the page's own rules lose to it, and above any element the page positions over the top
    # (bbc.com's menu button covered two digits of the time - seen on the printed page 1, K383)
    imp = ("display:block;position:relative;z-index:2147483647;visibility:visible;opacity:1;transform:none;"
           "float:none;width:auto;max-width:none;height:auto;border:1px solid #000;padding:6px 8px;"
           "margin:0 0 10px 0;background:#fff;color:#000;font:9pt/1.35 Arial,Helvetica,sans-serif;text-align:left")
    # K383b wording (five voices): what the copy is and is not - never «nothing is loaded» as a claim about the page
    block = ('<div style="%s">%s Web address: %s%s. Read %s. sha256 of the saved page: %s. This copy shows the saved '
             'page as a browser shows it with scripts off: text the page writes with scripts may be missing, text it '
             'keeps for browsers without scripts is shown, and its own print styles may hide menus or navigation. '
             'Images, style sheets and fonts at other addresses were not part of the capture and are not shown; '
             'opening or printing this copy loads nothing from the web.</div>'
             % (";".join(d + " !important" for d in imp.split(";")), e(MARK), e(url),
                " (asked for %s; the server redirected)" % e(asked) if asked else "", when,
                e(str(entry.get("sha256") or ""))))
    # K383b: the policy goes BEFORE every tag the page wrote. Placed after the page's <head>, text or an element before
    # that <head> (or a <head> inside a <template>) had already closed the head, the meta landed outside it, and the
    # spec ignores a policy there - Edge 159 then ran the page's handlers and loaded its images (measured; OCHY4GO the
    # same). First in the document, the tree builder puts it in <head> in every case.
    at = _LEAD.match(body).end()
    body = body[:at] + policy + style + body[at:]
    head = at + len(policy) + len(style)
    start = _body_at(body, head)
    start = start if start is not None else head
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
        p = shutil.which(name, path=env.get("PATH"))
        if p:
            return p, ""
    return None, "no Edge, Chrome or Chromium found (or set KROKAI_BROWSER to one)"


def command(browser, copy_path, pdf_path, profile):
    """The browser's command line: headless, its own header and footer off (they print the file's local path and the
    moment of printing), a throwaway profile, no extension, no host name resolves - the copy's policy already loads
    nothing. No `--blink-settings=scriptEnabled=false`: with it headless Chrome 158 exits 0 and writes no file
    (measured K383). K383b: the old name of the header switch too (Chrome's headless docs: «You may need to fall back
    to the old flag name, if using a previous version»), and no proxy - a proxy set as an IP address would be asked
    for a host name that `--host-resolver-rules` never sees (GROKBUILD, OCHY4GO)."""
    return [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
            "--print-to-pdf=" + pdf_path, "--user-data-dir=" + profile, "--no-first-run", "--no-default-browser-check",
            "--disable-extensions", "--disable-background-networking", "--disable-sync", "--no-proxy-server",
            "--host-resolver-rules=MAP * ~NOTFOUND", _as_uri(copy_path)]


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
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=30)
            else:
                import signal
                os.killpg(p.pid, signal.SIGKILL)
        except (OSError, subprocess.SubprocessError):
            p.kill()
        try:                # K383b: a kill that failed must not turn into a wait without end (MCSPARK13, GROKBUILD)
            p.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            pass
        return None, "", True


def _words(text):
    return collections.Counter(w.casefold() for w in _WORD.findall(text or ""))


def _ink(pix, pg, box, chars):
    """True when a reader can see text standing in `box`: a dark pixel per character at least, on paper that stays
    mostly light (a black box over black text shows no letter either)."""
    k = pix.width / (pg.rect.width or 1.0)
    x0, y0 = max(0, int(box.x0 * k)), max(0, int(box.y0 * k))
    x1, y1 = min(pix.width, int(box.x1 * k + 0.999)), min(pix.height, int(box.y1 * k + 0.999))
    if x1 <= x0 or y1 <= y0:
        return False
    n, st, s = pix.n, pix.stride, pix.samples
    dark = light = 0
    for y in range(y0, y1):
        row = s[y * st + x0 * n:y * st + x1 * n]
        for i in range(0, len(row), n):
            v = 0.299 * row[i] + 0.587 * row[i + 1] + 0.114 * row[i + 2] if n >= 3 else row[i]
            if v < INK:
                dark += 1
            else:
                light += 1
    return dark >= max(1, chars) and light >= 0.25 * (dark + light)


def _seen(fitz, pg, key, right, first):
    """'' when the page's margins hold krokai's two lines and nothing else, and krokai's lines there (on page 1 the
    block too) show ink; else «margins» or «unseen» (K383c). `key` / `right`: the two lines without white space."""
    W, H = pg.rect.width, pg.rect.height
    top, bottom, side = TOP_MM * _PT, BOTTOM_MM * _PT, SIDE_MM * _PT
    edge, body = [], []
    for sp in pg.get_texttrace():
        t = "".join(chr(c[0]) for c in sp.get("chars") or ())
        if not t.strip():
            continue
        b = fitz.Rect(sp["bbox"])
        cx, cy = (b.x0 + b.x1) / 2.0, (b.y0 + b.y1) / 2.0
        (edge if cy < top or cy > H - bottom or cx < side or cx > W - side else body).append((t, b, sp))
    ia = ib = 0
    for t, _b, _sp in edge:            # each margin box's spans come in its own order; the two boxes may interleave
        s = _WS.sub("", t)
        if key.startswith(s, ia):
            ia += len(s)
        elif right.startswith(s, ib):
            ib += len(s)
        else:
            return "margins"
    lines = list(edge)
    if first:                          # page 1's block: from its first words to its last, between the margins
        starts, ends = pg.search_for(MARK), pg.search_for("loads nothing from the web.")
        if starts:
            y0 = min(r.y0 for r in starts)
            y1 = max([r.y1 for r in ends if r.y0 >= y0] or [max(r.y1 for r in starts)])
            lines += [x for x in body if y0 - 1 <= (x[1].y0 + x[1].y1) / 2.0 <= y1 + 1]
    pix = pg.get_pixmap(dpi=DPI, alpha=False)
    for t, b, sp in lines:
        if sp.get("type") == 3 or (sp.get("opacity") if sp.get("opacity") is not None else 1) < 0.5 \
                or not _ink(pix, pg, b, len(_WS.sub("", t))):
            return "unseen"
    return ""


def verify(pdf_path, url, page_text, own=None, read=None):
    """What the PDF shows, read back by PyMuPDF: pages, the pages whose text holds the address, whether page 1 opens
    with the block, the share of the saved page's words it shows, the program that wrote it, and the pages whose text
    holds `own` - the copy's own file name, which only the browser's OWN header or footer prints (a browser that ignored
    the switches: the file's path and the moment of printing, the defect the copy exists to fix - OCHY4GO, MCSPARK13).
    With `read` (the top-right line's words, `read_line`) also what a READER sees (K383c): the pages that lack «<read>
    · page N of M» for their own N and M, the pages whose margins hold any text but krokai's two lines, and the pages
    where krokai's lines (page 1: the block too) show no ink or are drawn invisible. None without PyMuPDF; a PDF it
    cannot read raises."""
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return None
    doc = fitz.open(pdf_path)
    try:
        key = _WS.sub("", "Web address: " + url)
        texts = [pg.get_text() for pg in doc]
        meta = doc.metadata or {}
        late = {"noread": [], "margins": [], "unseen": []}
        n = len(texts)
        for pg in doc if read is not None else ():
            i = pg.number + 1
            right = _WS.sub("", "%s · page %d of %d" % (read, i, n))
            if right not in _WS.sub("", texts[i - 1]):
                late["noread"].append(i)
            got = _seen(fitz, pg, key, right, i == 1)
            if got:
                late[got].append(i)
    finally:
        doc.close()
    a, b = _words(page_text), _words("".join(texts))
    total = sum(a.values())
    out = {"pages": len(texts), "missing": [i + 1 for i, t in enumerate(texts) if key not in _WS.sub("", t)],
           "footer": [i + 1 for i, t in enumerate(texts) if own and own in _WS.sub("", t)],
           "mark": bool(texts) and _WS.sub("", MARK) in _WS.sub("", texts[0]),
           "words": round(sum(min(c, b[w]) for w, c in a.items()) / total, 3) if total else None,
           "renderer": " ".join(x for x in (meta.get("creator"), meta.get("producer")) if x)[:200] or None}
    out.update(late)
    return out


def make(cfg, entry, printer=print, find=None, run=None, timeout=TIMEOUT, quiet_other=False):
    """Make and record the filing copy of one capture (`entry`: its manifest line). 0 = a PDF with the address on
    every page, checked (or, with `quiet_other`, a capture that is no HTML page); 4 = the static copy to print by
    hand, with the reason; 1 = none. A PDF is kept only when krokai read the address back from every page."""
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
    with open(src, "rb") as f:
        data = f.read()
    if not capture.sniff_html(capture._media(ctype), data):     # capture's own rule: a missing type is sniffed (I7)
        if quiet_other:
            printer("   no filing copy: krokai makes one of an HTML page; this capture is «%s» - a captured PDF "
                    "prints no web address of its own (not built yet)" % (clean(ctype, 80) or "no Content-Type"))
            return 0
        printer("🔴 %s - a filing copy is made of an HTML page; this capture is «%s» (a captured PDF carries no "
                "address of its own: not built yet)" % (entry["path"], clean(ctype, 80) or "no Content-Type"))
        return 1
    copy = static_copy(capture._decode(data, ctype), entry)
    url = _shown(entry.get("final_url") or entry.get("url") or "")
    work = tempfile.mkdtemp(prefix="krokai-filing-")
    try:
        own = "krokai-copy-" + secrets.token_hex(6)     # only the browser's own header or footer would print it
        cp = os.path.join(work, own + ".html")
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
                try:
                    checked = verify(pdf, url, str(readers.read_any(src) or ""), own=own,
                                     read=read_line(*times(entry)))
                except Exception as exc:                                      # noqa: BLE001 - a damaged PDF (F9)
                    why, pdf = "krokai could not read the PDF the browser wrote (%s)" % type(exc).__name__, None
                else:
                    if checked is None:   # K383b: no PDF is kept unchecked (OCSPARK13GO, GROKBUILD, GROK420)
                        why, pdf = ("PyMuPDF is not installed, so krokai cannot read the address back from a PDF "
                                    "(pip install \"krokai[pdf]\")"), None
                    elif checked["footer"]:
                        why, pdf, checked = ("the browser printed its own header or footer (the copy's file path) on "
                                             "%d page(s) - it ignored the switch that turns them off"
                                             % len(checked["footer"])), None, None
                    elif checked["missing"] or not checked["mark"] or not checked["pages"]:
                        why = ("the browser printed the address on %d of %d page(s)%s - a browser older than Chromium "
                               "131 prints no page margins, and a page's own styles can push them out"
                               % (checked["pages"] - len(checked["missing"]), checked["pages"],
                                  "" if checked["mark"] else " and page 1 lacks the block"))
                        pdf, checked = None, None
                    elif checked["noread"]:         # K383c: the time and «page N of M» are read back too
                        why, pdf, checked = ("the browser printed the time read and «page N of M» on %d of %d page(s)"
                                             % (checked["pages"] - len(checked["noread"]), checked["pages"])), None, None
                    elif checked["margins"]:        # K383c: a second address or time a reader would see (measured)
                        why, pdf, checked = ("the page prints its own text in the page margins on %d page(s) - a reader "
                                             "would see it beside krokai's address and time" % len(checked["margins"])
                                             ), None, None
                    elif checked["unseen"]:         # K383c: covered, or drawn without ink (measured, OCHY4GO)
                        why, pdf, checked = ("krokai's address, time or page-1 block shows no ink on %d page(s) - the "
                                             "page covers it or draws it invisibly" % len(checked["unseen"])), None, None
        return _keep(cfg, entry, src, pdf or cp, "pdf" if pdf else "html", checked, why, printer)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def on_capture(cfg, entry, printer=print):
    """capture's `on_kept` hook: the filing copy of a page just kept - a capture that is not an HTML page gets one plain
    line, never a red one after a capture that succeeded (MCSPARK13, GROKBUILD)."""
    return make(cfg, entry, printer=printer, quiet_other=True)


def _keep(cfg, entry, src, made, fmt, checked, why, printer):
    root = cfg.root
    stem = os.path.splitext(os.path.basename(src))[0]
    dest = None
    try:                                     # K383c: a name that cannot be reserved is a red line, never a traceback
        dest = capture._reserve(os.path.dirname(src), stem + ".filing." + fmt)
        shutil.copyfile(made, dest)
        st = os.stat(dest)
        ev = {"event": "derive", "path": evidence.rel(dest, root), "sha256": evidence.sha256_file(dest),
              "size": st.st_size, "mtime_ns": st.st_mtime_ns, "kind": evidence.FILING, "of": entry["sha256"],
              "of_path": entry["path"], "language": None, "at": evidence._now(), "by": evidence._by(),
              "address": entry.get("final_url") or entry.get("url"), "read_at": entry.get("captured_at"),
              "read_local": entry.get("captured_local"), "format": fmt,
              "renderer": (checked or {}).get("renderer"), "pages": (checked or {}).get("pages"),
              "words_shown": (checked or {}).get("words"), "checked": bool(checked),
              "why": None if checked else (why or "no browser")}       # K383b: the reason stays with the copy
        evidence.append(root, [ev])
    except BaseException as exc:            # nothing written stays without its line (K375c, B8)
        if dest:
            capture._drop(printer, dest)
        if not isinstance(exc, Exception):
            raise
        printer("🔴 no filing copy - it could not be recorded (%s: %s); the file was removed"
                % (type(exc).__name__, str(exc)[:200]))
        return 1
    if fmt == "pdf" and checked:
        printer("✅ filing copy: %s - %d page(s); on every page the web address, the time read and «page N of M» "
                "read back from the PDF and printed with ink, nothing else in its margins (checked)"
                % (ev["path"], checked["pages"]))
        if checked["words"] is not None:
            printer("   %s it shows %d%% of the words krokai reads in the saved page - the rest the page's own styles "
                    "hide in print%s" % ("🟡" if checked["words"] < WORDS_LOW else "  ", round(100 * checked["words"]),
                                         "; compare it with the page before filing" if checked["words"] < WORDS_LOW
                                         else ""))
        printer("   file THIS copy: a printout of the saved .html shows the file's own path and the moment of printing,"
                " not the web address (the AAO gave such a printout no weight - DEC212023_01B2203); the address must "
                "be the document's own page, not the site's home page (the same decision)")
        return 0
    printer("🟡 filing copy: %s - the static copy, no PDF (%s). Print it from Chrome or Edge with «Headers and "
            "footers» OFF: a browser's own footer prints the file's path, its header the moment of printing; the copy "
            "carries the web address and the time itself (on every page in Chromium 131+, on page 1 elsewhere)"
            % (ev["path"], why or "no browser"))
    return 4


def make_for_path(cfg, path, printer=print, find=None, run=None):
    """`krokai capture --filing-copy <saved page>`: the filing copy of a page captured before."""
    _live, entry, bad = evidence._live_at(cfg, path)
    if entry is None and not os.path.isabs(path):       # a path as the record writes it, from any folder (GROKBUILD)
        _live, entry, bad = evidence._live_at(cfg, os.path.join(cfg.root, path))
    if bad:
        printer("🔴 the evidence manifest has %d damaged line(s) (`krokai evidence` names them) - repair them first"
                % len(bad))
        return 1
    if entry is None:
        printer("🔴 %s - not in the evidence record: `krokai capture` records each page it keeps" % path)
        return 1
    return make(cfg, entry, printer=printer, find=find, run=run)
