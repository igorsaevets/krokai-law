# -*- coding: utf-8 -*-
"""The fact bank's file format: an entry's heading and fields, read without the `facts` command around it (K403).

K403 (2026-12-17): `facts add --exhibit` reads the exhibit ids the evidence record holds (`evidence.recorded_ids`), and
`evidence` reads the fact bank to say when a fact was sliced from bytes other than the intake's (`_facts_agree`). With
the reader inside `facts`, the two modules imported each other - a cycle the K194 ratchet names. The reader moved here,
word for word; `facts` imports these names back, so `facts.read_bank` and `facts.fid` still answer."""
from __future__ import annotations

import io
import re

_ENTRY_RE = re.compile(r"(?m)^### (F-\d{1,4})[ \t]*$")
_FIELD_RE = re.compile(r"(?m)^- ([A-Za-z0-9 ]+): (.*)$")


def fid(s):
    """«F-12» / «F-012» -> «F-012», the bank's own spelling."""
    return "F-%03d" % int(s.split("-")[1])


def read_bank(path):
    """{id: entry} - entry fields lowercased (`exhibit`, `file`, `sha256`, `page`, `text layer`) + `slice`; None when
    the file does not exist."""
    try:
        with io.open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return None
    out = {}
    heads = list(_ENTRY_RE.finditer(text))
    for i, m in enumerate(heads):
        body = text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        e = {k.strip().lower(): v.strip() for k, v in _FIELD_RE.findall(body)}
        e["slice"] = " ".join(ln[1:].strip() for ln in body.splitlines() if ln.startswith(">")).strip()
        out[fid(m.group(1))] = e
    return out


# K382c (design K382b D3): a wage table prints a figure in one ROW, its statistic in a column HEADER, its period and
# place in a TITLE and its top-coding in a NOTE. One slice held every attribute, so a drafter sliced too little (the
# header is not in the row: «90th percentile» could never be held) or too much (a slice across rows held other rows'
# codes and figures). A salary side may carry the three as slices of the SAME file, each a `- <Role> slice:` line;
# an entry banked without them has none and reads as before.
ROLES = ("title", "header", "note")


def role_slices(e):
    """{role: slice} of one entry's role slices - {} for an entry banked without them."""
    return {r: e["%s slice" % r] for r in ROLES if (e or {}).get("%s slice" % r)}


def row_slices(e):
    """[slice] of one entry's other ROW cells (K382e: `--row-cell`, a workbook row's code or occupation cell - each
    its own cell's stored characters, never joined), in the order banked; [] for any other entry."""
    out, n = [], 1
    while (e or {}).get("row slice %d" % n):
        out.append(e["row slice %d" % n])
        n += 1
    return out


def slices_of(e):
    """Every slice of one entry, the row (its `>` slice and its other row cells) first: `check`'s number hold reads them
    all - a top-coded figure stands only in the footnote, the year only in the title."""
    return [s for s in [(e or {}).get("slice")] + row_slices(e) + list(role_slices(e).values()) if s]
