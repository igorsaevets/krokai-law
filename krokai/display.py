# -*- coding: utf-8 -*-
"""Text a web page or a server sent, made safe to print (K375c).

Why. `krokai capture` prints what a server and a page sent - a redirect's Location, a title, a Content-Type, a date
value the page wrote - and an agent reads that console. The K375 panel (2026-12-15, eight voices of eight) found such
strings printed raw: a date value holding «\\n🔴 not captured» printed a fake status line of its own (measured by
grokbuild), and a direction mark (U+202E) or an escape sequence reorders or recolours what a person reads. A record
keeps what was sent; what is PRINTED goes through `clean`.

`shell_url`: the line that tells a person how to save a refused page by hand quotes the address inside a shell
command; an address holding `$(...)` or a backtick would run in bash or PowerShell when pasted.
"""
from __future__ import annotations

import unicodedata

__all__ = ["clean", "shell_url"]

# Cc controls (C0, DEL, C1), Cf format characters (direction marks and isolates, zero-width characters, the soft
# hyphen, U+FEFF, the Tag characters U+E0000-E007F), Cs lone surrogates (a JSON «\ud800» - printing one raises),
# Co private use, Zl / Zp the line and paragraph separators.
_HIDE = frozenset(("Cc", "Cf", "Cs", "Co", "Zl", "Zp"))
# Inside double quotes bash runs `$(...)`, backticks and «!» (history), PowerShell `$(...)` and backticks; a quote or a
# backslash ends or escapes the quoting. Each is written as its percent-escape, as are spaces and anything not ASCII.
_SHELL = frozenset("$`\"'\\!")


def clean(text, cap=300):
    """`text` as one printable line: each character of the categories above becomes a space, runs of white space one
    space, at most `cap` characters (the last one «…» when cut). None -> ""."""
    if text is None:
        return ""
    s = "".join(" " if unicodedata.category(c) in _HIDE else c for c in str(text))
    s = " ".join(s.split())
    return s if len(s) <= cap else s[:max(cap - 1, 0)] + "…"


def shell_url(url):
    """`url` with every character a shell would act on inside double quotes - and every space, control character
    and non-ASCII character - written as its percent-escape (UTF-8), so the address can stand in a command line."""
    out = []
    for c in str(url or ""):
        if c in _SHELL or not (33 <= ord(c) <= 126):
            out.append("".join("%%%02X" % b for b in c.encode("utf-8", "surrogatepass")))
        else:
            out.append(c)
    return "".join(out)
