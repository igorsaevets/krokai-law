# -*- coding: utf-8 -*-
"""Unfilled template placeholders in what you file: «Date: [filing date]», «[CLIENT NAME]», «on ________, the ...».

K052 (2026-12-04). The one slip a reviewer sees first in a filed paper is a template slot nobody filled, and nothing in
krokai looked for it: K027's marker vocabulary reads the drafter's own `[MISSING: ...]` / `[CONFLICT: ...]` notes and, on
purpose, nothing else - legal text is full of brackets. Measured first, on a copy of a real matter: an AI-written cover
letter carried «Date: [filing date]» through four versions in a row (the copy actually sent had the date typed in by
hand); the matter's draft archive held «[Date]» ×18, «[Email]», «[PHONE]», «[ZIP]», «[DATE]», «[MONTH, YEAR]» and
inline blanks «____». The law the same matter cites (317 files, 27 M characters, and a 442-file law shelf) holds the
shapes a naive detector would take: «[Reserved]» ×231, «[GRAPHIC]», a bracketed citation «[8 USCIS-PM G.7]», alterations
«[the beneficiary]», a slip opinion's page blank «596 U. S. ____ (2022)» and «___ F.3d ___», a table of contents' leader
«______ 2», the Policy Manual's own instruction «REQUEST FOR TRANSFER OF PENDING FORM I-485 [receipt number] ...», a
statute's form text «before midnight on [date]», a published memo's «[Date signed]», «title XX» (a roman numeral), «TK
Elevator Corp.» (a name). So a placeholder here is a SHAPE PLUS A VOCABULARY, never a bracket alone:

1. a bracket whose words are ALL template words with at least one slot head - «[Date]», «[filing date]», «[CLIENT
   NAME]», «[City, State ZIP]», «[дата подачи]» - or that opens with an instruction («[Insert ...]», «[Вставить ...]»),
   or holds nothing but a blank or a fill mark («[___]», «[●]», «[XX]», «[?]»). A digit, a citation, an alteration
   («[T]he», «[the beneficiary]») or an editorial note («[sic]», «[Reserved]») is never one.
2. a run of 3+ underscores - never a rule line, a signing block («Signature: ____» and the lines beside it), a
   citation's page blank («590 U.S. ___», «___ F. Supp. 2d ___», «at ___»), or a table-of-contents leader.
3. TBD / TBA / TODO / FIXME as capital words; an X mask of 2+ groups («XX/XX/XXXX», «XXX XX, XXXX», «$X,XXX»); the
   prompt of an unfilled Word content control («Click or tap here to enter text.»); «lorem ipsum»; «{{ name }}».

🔴 INSIDE A QUOTATION IT MAY BE THE SOURCE'S OWN. The law quotes its own slots (the Policy Manual's «[receipt number]»,
a statute's «[date]») - and the same words outside quotation marks are the drafter's unfilled copy of that instruction.
So a placeholder inside a quotation is named with that doubt and never gated; one outside is the drafter's.

WHERE IT REPORTS. `check` names every placeholder of a filed draft (tier A): the file, the line (a text file) or the
words around it (a Word file), the placeholder. Tiers B and C get one count line each - guides and templates carry
placeholders by design. Never `check`'s exit code (the advisory-block rule of K023 / K027 / K043b). `close` [8] refuses
while a tier-A draft carries a slot, an instruction, a fill mark, TBD ..., a Word prompt or a template field OUTSIDE a
quotation (`GATED`); a blank and an X mask are read, never gated. Measured before it was allowed to (A1 rule 2): see
`krokai/cli.py` `cmd_close`.
"""
from __future__ import annotations

import re

__all__ = ["find", "scan", "print_block", "report_md", "gated", "why_yellow", "where", "GATED", "TEXT_EXT"]
# The kinds `close` refuses on (outside a quotation). Not «blank» or «mask»: measured in the law a real matter cites,
# 44 underscore runs that are no placeholder of the drafter's (a redacted name in an AAO decision, a court caption) and
# a guidance page's «XXX XX, XXXX» - a filed draft that block-quotes one would be refused for ever.
GATED = ("slot", "instruction", "fill mark", "to fill", "Word prompt", "template field", "filler")

_W = r"[^\W\d_]+(?:[-'’][^\W\d_]+)*"           # a word: letters of any script, inner hyphens / apostrophes
_WORD = re.compile(_W)
# A slot needs one HEAD and may hold only template words around it. «state», «country», «title» alone are not heads:
# «[the State]» is an alteration in every second opinion that quotes a statute.
HEADS = frozenset("""date dates name names address phone telephone tel fax email e-mail zip zipcode postcode city
month year amount number a-number dob
дата даты имя фио фамилия адрес телефон номер город индекс сумма""".split())
QUALS = frozenset("""filing full first last middle family given legal maiden your my his her their our client client's
applicant applicant's beneficiary beneficiary's petitioner petitioner's employer employer's company company's attorney
attorney's recipient recipient's recommender recommender's referee signer sender author officer case receipt birth
current today today's mailing home work street state country zip code postal contact job title position signature
submission approval start end interview hearing notice priority expiration issue day of the a an and or s
подачи рождения полное полностью ваше ваш ваша клиента заявителя заявитель получателя дата""".split())
_FUNCTION = frozenset("of the a an and or s".split())
# An opening word that makes the whole bracket an instruction to whoever fills the template.
INSTRUCT = frozenset("""insert enter fill type describe specify provide explain add
вставить вставьте указать укажите добавить добавьте заполнить заполните вписать впишите описать опишите""".split())
_BRACKET = re.compile(r"\[([^\[\]\n]{1,80})\]")
_FILL_ONLY = re.compile(r"_+|[●•▪■◼]+|[Xx]{2,}|\?+")
_BLANK = re.compile(r"(?<![^\W_])_{3,}(?![^\W_])")
# A signing block: the blank is a line to sign or date by hand, which a printed declaration is SUPPOSED to carry -
# «Signature: ____», a jurat «Subscribed and sworn ... this ___ day of ___», «Executed on ________, 2025».
_SIGNING = re.compile(r"(?i)\b(?:signature|signed|sign here|print(?:ed)? name|name \(print|signatory|executed|sworn|"
                      r"subscribed|notary|notarized|day of|подпись)\b|^\s*by:|/s/")
_LABEL = re.compile(r"(?i)\b(?:date|dated|name|title|дата|фио)\s*:?\s*$")
# A citation's page or volume blank - the proper form until the reporter prints the page: «596 U. S. ____ (2022)»,
# «___ F.3d ___», «589 U. S., at ___», «Id., at ___», «110 Stat. 3009, ____». Measured in the law a real matter cites:
# a PDF line break may stand between the reporter and the blank («594 U. S. ⏎___ (2021)»).
_REPORTER = (r"(?:U\.\s?S\.|S\.\s?Ct\.|L\.\s?Ed\.(?:\s?2d)?|F\.\s?(?:2d|3d|4th)|F\.\s?Supp\.(?:\s?[23]d)?|"
             r"F\.\s?App['’]x|Fed\.\s?Appx\.?|I\.?\s?&\s?N\.?\s?Dec\.|B\.\s?R\.|Fed\.\s?Cl\.|Vet\.\s?App\.|Stat\.|WL)")
_CITE_BEFORE = re.compile(r"(?:%s(?:\s*\d[\d-]*)?|\b[Ii]d\.|\bsupra|\bslip op\.)\s*,?\s*(?:at\s*)?$" % _REPORTER)
_CITE_AFTER = re.compile(r"^\s*%s" % _REPORTER)
_LEADER = re.compile(r"\s*\d{1,3}(?:[ \t]*(?:\n|$)|\s+[A-Z])")
_TOKENS = [
    ("to fill", re.compile(r"(?<![\w-])(?:TBD|TBA|TODO|FIXME)(?![\w-])")),
    ("mask", re.compile(r"(?<![\w$])X{2,}(?:[ /.,:-]{1,2}X{2,})+(?![\w])|\$\s?X{1,3}(?:,X{3})+(?:\.X{2})?(?![\w])"
                        r"|(?<![\w])A-?X{3}-?X{3}-?X{3}(?![\w])")),
    ("Word prompt", re.compile(r"(?i)\bclick (?:or tap )?here to enter (?:text|a date)\b|\bclick or tap to enter a date\b"
                               r"|\bchoose an item\b")),
    ("filler", re.compile(r"(?i)\blorem ipsum\b")),
    ("template field", re.compile(r"\{\{\s*[^{}\n]{1,40}?\s*\}\}")),
]
TEXT_EXT = (".md", ".txt", ".markdown")
_OPEN, _CLOSE = ("“", "«", "‘‘", "``"), ("”", "»", "’’", "''")


def _words(s):
    return [w.lower().replace("’", "'") for w in _WORD.findall(s)]


def bracket_kind(content):
    """Why `[content]` is a placeholder - "slot", "instruction", "fill mark" - or None."""
    s = content.strip()
    if not s:
        return None
    if _FILL_ONLY.fullmatch(s):
        return "fill mark"
    w = _words(s)
    if not w:
        return None
    if w[0] in INSTRUCT:
        return "instruction"                         # «[Insert 3 examples]» - a number does not fill it
    if re.search(r"\d", s):
        return None                                  # a citation, a footnote number, a date that is there
    if any(x in HEADS for x in w) and all(x in HEADS or x in QUALS for x in w) and w[-1] not in _FUNCTION:
        return "slot"
    return None


def _line_of(text, i):
    a = text.rfind("\n", 0, i) + 1
    b = text.find("\n", i)
    return a, (b if b >= 0 else len(text))


def _neighbours(text, a, b, n=2):
    """The `n` nearest non-empty lines above the line [a, b) and the `n` nearest below it (a Word paragraph is a line):
    a signing block is a drawn line, a name, a title and a date, one per line («Date: ____» sits two lines under the
    signature line)."""
    up = [x for x in reversed(text[max(0, a - 2000):a].split("\n")[:-1]) if x.strip()][:n]
    down = [x for x in text[b + 1:b + 2001].split("\n") if x.strip()][:n]
    return up + down


def _drawn(line):
    """A line that is nothing but a drawn line of underscores - a signature line, a rule."""
    return "_" in line and not re.sub(r"[_\s|:.\-*\\]", "", line)


def _blank_ok(text, a, b):
    """True when the underscore run [a, b) is NOT a placeholder: a rule, a signing block, a citation blank, a leader."""
    la, lb = _line_of(text, a)
    line = text[la:lb]
    if _drawn(line):
        return True                                                    # a rule line / a signature line / a border
    before = text[max(0, a - 60):a]
    before = " ".join(before[before.rfind("\n\n") + 2 if "\n\n" in before else 0:].split())
    after = text[b:b + 60]
    after = after[:after.find("\n\n")] if "\n\n" in after else after
    if _CITE_BEFORE.search(before + " ") or _CITE_AFTER.search(after):
        return True                                                    # «590 U.S. ___», «___ F.3d», «at ___»
    if b - a >= 6 and _LEADER.match(after):
        return True                                                    # «Who May File? ________ 2»
    if _SIGNING.search(line):
        return True
    near = _neighbours(text, la, lb)
    others = _BLANK.findall(line[:a - la] + " " + line[b - la:])
    cue = any(_SIGNING.search(x) or _drawn(x) for x in near) or any(len(r) >= 10 for r in others)
    if cue and (_LABEL.search(text[la:a]) or not text[la:a].strip(" \t:")):
        return True                                                    # the date / name line of a signing block
    return False


def in_quotation(text, i):
    """Is offset `i` inside a quotation: a Markdown block quote line, or an open quotation mark earlier in its
    paragraph (curly, guillemets, doubled single marks, or an odd count of straight ones)."""
    ls = text.rfind("\n", 0, i) + 1
    if text[ls:ls + 1] == ">":
        return True
    p = text.rfind("\n\n", 0, i)
    para = text[p + 2 if p >= 0 else 0:i]
    depth = sum(para.count(o) for o in _OPEN) - sum(para.count(c) for c in _CLOSE)
    return depth > 0 or para.count('"') % 2 == 1


def find(text):
    """Every placeholder in `text` (a draft as its page renders): [{kind, text, start, end, in_quote}], in order."""
    out = []
    if not text:
        return out
    for m in _BRACKET.finditer(text):
        a, b = m.span()
        if text[b:b + 1] == "(" or text[a - 1:a] == "!" or m.group(1).startswith("^"):
            continue                                                   # a link, an image, a footnote mark
        if re.match(r"[ \t]*:", text[b:b + 2]) and text[text.rfind("\n", 0, a) + 1:a].strip() == "":
            continue                                                   # a link reference definition
        k = bracket_kind(m.group(1))
        if k:
            out.append({"kind": k, "text": m.group(0), "start": a, "end": b})
    taken = [(x["start"], x["end"]) for x in out]
    for m in _BLANK.finditer(text):
        a, b = m.span()
        if any(s <= a < e for s, e in taken) or _blank_ok(text, a, b):
            continue
        out.append({"kind": "blank", "text": m.group(0), "start": a, "end": b})
    for kind, rx in _TOKENS:
        for m in rx.finditer(text):
            a, b = m.span()
            if any(s <= a < e for s, e in taken):
                continue
            out.append({"kind": kind, "text": m.group(0), "start": a, "end": b})
    out.sort(key=lambda x: x["start"])
    for x in out:
        x["in_quote"] = in_quotation(text, x["start"])
    return out


def _context(text, a, b, n=50):
    pa = text.rfind("\n\n", 0, a)
    pb = text.find("\n\n", b)
    lo = max(pa + 2 if pa >= 0 else 0, a - n)
    hi = min(pb if pb >= 0 else len(text), b + n)
    s = " ".join(text[lo:hi].split())
    return ("…" if lo > (pa + 2 if pa >= 0 else 0) else "") + s + ("…" if hi < (pb if pb >= 0 else len(text)) else "")


def _shown(x):
    t = x["text"]
    if x["kind"] == "blank":
        return "%s (%d underscores)" % ("_" * min(len(t), 8), len(t))
    return " ".join(t.split())


def scan(docs):
    """`run.scan_matter`'s placeholder pass. `docs`: its [(tier, file, body, mtime)] - tool output (tier D) is never read.
    -> {"found": [{tier, file, line, kind, text, in_quote, context}], "counts": {tier: {"n", "files"}}}. `line` is the
    line of a text file (.md / .txt), None for a Word file: its lines are not what Word shows."""
    from .citations import rendered_view
    found = []
    for d in docs:
        tier, rel, body = d[0], d[1], d[2] or ""
        if tier == "D" or not body:
            continue
        view, offs = rendered_view(body)
        text_file = rel.lower().endswith(TEXT_EXT)
        for x in find(view):
            raw = offs[x["start"]] if offs else x["start"]
            found.append({"tier": tier, "file": rel.replace("\\", "/"), "kind": x["kind"], "text": _shown(x),
                          "in_quote": x["in_quote"], "line": body.count("\n", 0, raw) + 1 if text_file else None,
                          "context": _context(view, x["start"], x["end"])})
    counts = {}
    for t in "ABC":
        xs = [f for f in found if f["tier"] == t]
        counts[t] = {"n": len(xs), "files": len({f["file"] for f in xs})}
    return {"found": found, "counts": counts}


def _pl(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def where(f):
    return "%s%s" % (f["file"], " line %d" % f["line"] if f.get("line") else "")


def gated(f):
    """`close` refuses on this one: a slot / an instruction / TBD ... OUTSIDE a quotation. A blank and an X mask are
    read, never gated - a declaration printed to be dated by hand, a form and a redacted decision carry them too."""
    return not f["in_quote"] and f["kind"] in GATED


def why_yellow(f):
    if f["in_quote"]:
        return "inside a quotation: the source's own, or yours?"
    if f["kind"] == "blank":
        return "a blank: yours to fill - unless it is printed to be filled by hand, or a form's or a redacted source's"
    return "an X mask: yours to fill - unless the source you quote prints it"


def print_block(ph, printer=print, limit=20):
    if not ph or not ph.get("found"):
        return
    a = [f for f in ph["found"] if f["tier"] == "A"]
    c = ph.get("counts") or {}
    if a:
        red = [f for f in a if gated(f)]
        printer("\nUnfilled placeholders in filed drafts (tier A) - %s in %s (🔴 %d `close` refuses, 🟡 %d to read); "
                "never in this exit code:" % (_pl(len(a), "placeholder"), _pl(len({f["file"] for f in a}), "file"),
                                             len(red), len(a) - len(red)))
        for f in (red + [f for f in a if not gated(f)])[:limit]:
            if gated(f):
                printer("  🔴 %s: %s" % (where(f), f["text"]))
            else:
                printer("  🟡 %s: %s - %s" % (where(f), f["text"], why_yellow(f)))
            printer("       «%s»" % f["context"][:200])
        if len(a) > limit:
            printer("  ... and %d more (REPORT.md)" % (len(a) - limit))
    for t, label in (("B", "guides and checklists"), ("C", "research and notes")):
        if (c.get(t) or {}).get("n"):
            printer("%s tier %s (%s): %s in %s - templates and notes carry them; not listed"
                    % ("  " if a else "\nUnfilled placeholders:", t, label, _pl(c[t]["n"], "placeholder"),
                       _pl(c[t]["files"], "file")))


def _cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def report_md(ph):
    if not ph or not ph.get("found"):
        return []
    a = [f for f in ph["found"] if f["tier"] == "A"]
    c = ph.get("counts") or {}
    md = ["## Unfilled placeholders", "",
          "A template slot nobody filled - «[Date]», «[filing date]», «[CLIENT NAME]», a blank «____» in prose, TBD, "
          "Word's «Click or tap here to enter text.». Read by shape AND vocabulary: a bracket counts only when every word "
          "is a template word (date, name, address, phone, email ...) or it opens with an instruction («[Insert ...]»); "
          "a citation, an alteration («[T]he», «[the beneficiary]»), «[sic]», «[Reserved]», a signing line, a slip "
          "opinion's «596 U.S. ___» and a table-of-contents leader never count. 🔴: `krokai close` refuses while a "
          "filed draft carries one. 🟡: read it - inside a quotation a slot may be the source's own text (the law "
          "quotes its own forms), and a blank or an X mask may be printed to be filled by hand or copied from a form "
          "or a redacted decision. These lines never change `check`'s exit code.", ""]
    if a:
        md += ["| | file | line | placeholder | the words around it |", "|---|---|---|---|---|"]
        for f in sorted(a, key=lambda f: (not gated(f), f["file"], f["line"] or 0)):
            md.append("| %s | `%s` | %s | %s | %s |" % ("🔴" if gated(f) else "🟡 " + why_yellow(f),
                                                    _cell(f["file"]), f["line"] or "-", _cell(f["text"]),
                                                    _cell(f["context"])))
        md.append("")
    else:
        md += ["None in the filed drafts (tier A).", ""]
    for t, label in (("B", "guides and checklists"), ("C", "research and notes")):
        if (c.get(t) or {}).get("n"):
            md.append("* tier %s (%s): %s in %s - not listed: templates and notes carry them by design"
                      % (t, label, _pl(c[t]["n"], "placeholder"), _pl(c[t]["files"], "file")))
    return md + [""]
