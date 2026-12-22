# -*- coding: utf-8 -*-
"""Translations and the translator's certificate - what krokai reads about them, in one place (K378c, 2026-12-18).

🔴 K378 part 1 (2026-12-17, a synthetic probe matter): `check --filing` passed, with ✅ and exit
0, quotations held by a translation with NO certificate, by one whose certificate lacks the competence statement and by
one whose own first line says it is a machine translation - and no line of `check`, REPORT.md or `next` named a
translation or a certificate. A certificate's bytes were hashed and its words never read, so a complete certificate and a
half one read alike; `requests` asked to take in a certificate the record already held (finding (f)) and called a
translation «ok» when its certificate file had changed or gone (K378b's V2). Ten design opinions were read (K378b).

What krokai may say here, and only this (8 C.F.R. § 103.2(b)(3) names exactly two statements):
- whether the certificate is recorded and its file holds the bytes it was recorded with - a RECORD fact, the one thing
  `close --filing` / `next` gate on (`gate_line`);
- whether the rule's two statements stand in the certificate's OWN words krokai read (`statements`) - never whether a
  translation is right, never «certified»: an agent preparing the petition acts on these words and can write a
  certificate's text to make a line go (ten design voices; the agent rule in `agent_rules.py`). A word reading never
  gates, never moves an exit code: a scanned certificate is common, and a gate on words rewards writing the words;
- whether the translation or its certificate describes itself as machine-made (`markers`) - a line to read, never
  «invalid»; no marker never means a person translated it.

A leaf: the standard library, `readers` and `_pdfengine` only - never `evidence` (the caller passes the record's lines;
K194's ratchet, the `slots.translation_maps` pattern; the K378b voices whose leaf imported `evidence` made a cycle).
"""
from __future__ import annotations

import hashlib
import os
import re

__all__ = ["RULE", "RULE_CITE", "RULE_URL", "RULE_READ", "ACCURACY", "COMPETENCE", "IFR", "IFR_CITE", "IFR_URL",
           "IFR_READ", "MARKERS", "FOUND", "NOT_FOUND", "NOT_READ", "parse_pages", "page_numbers", "certificates",
           "certificate_state", "certificate_text", "statements", "markers", "reading", "flags", "cert_cell",
           "filing_words", "gate_count", "gate_line", "GATE_DO", "look_lines", "report_md", "summary",
           "TRANSLATION_RULE", "ISO639_URL", "ENGLISH", "NO_WORDS",
           "CODES_HELP", "parse_codes", "stated", "need",
           "UNLINKED_TITLE", "UNLINKED_NOTE", "unlinked_command", "unlinked_text", "unlinked_words",
           "PM_CITE", "PM_URL", "PM_READ", "PM_SUMMARY", "PM_NOTE_74", "SCOPES", "METHODS", "SCOPE_NOT", "METHOD_NOT",
           "made_cell", "made_notes", "fact_translation", "fact_concern"]

# ------------------------------------------------------------------------------------------------ the rule, verbatim
# Read at eCFR /current/ 2026-12-17T19:12:36Z (K378 part 1, Python requests, robots.txt allowed); a
# re-read 2026-12-18 with Python requests was sent to unblock.federalregister.gov (eCFR's anti-bot page) - the words
# stand as read the day before.
RULE_CITE = "8 C.F.R. § 103.2(b)(3)"
RULE = ("(3) Translations. Any document containing foreign language submitted to USCIS shall be accompanied by a full "
        "English language translation which the translator has certified as complete and accurate, and by the "
        "translator's certification that he or she is competent to translate from the foreign language into English.")
RULE_URL = "https://www.ecfr.gov/current/title-8/chapter-I/subchapter-B/part-103/subpart-A/section-103.2"
RULE_READ = "2026-12-17"
ACCURACY = "complete and accurate"
COMPETENCE = "competent to translate from the foreign language into English"
# K378b V4: `twins.TRANSLATION_RULE` was krokai's own paraphrase after the citation and a colon - it reads from here now
TRANSLATION_RULE = "%s: «%s»" % (RULE_CITE, RULE[len("(3) Translations. "):])
# The IFR's preamble, re-read 2026-12-18T01:51:54Z (govinfo HTML, Python requests)
IFR = ("DHS has explored the acceptance of document translations provided by automated translation tools but has "
       "determined they do not currently ensure sufficient accuracy and reliability in the translation to meet DHS "
       "requirements.")
IFR_CITE = "FR Doc. 2026-16313 (August 11, 2026), preamble"
IFR_URL = "https://www.govinfo.gov/content/pkg/FR-2026-08-11/html/2026-16313.htm"
IFR_READ = "2026-12-18"
# 🔴 K378f (K378b D12): beside a translation a person states PARTIAL - the Policy Manual's own words, re-read
# 2026-12-22T07:32:58Z with Python requests (robots.txt allowed; 259 721 bytes, sha256 1046dbbf64365838…; the page
# «Current as of December 18, 2026»): Section E.1's last sentence and its footnote 74's parenthesis, verbatim
PM_CITE = "USCIS Policy Manual, Volume 1, Part E, Chapter 6, Section E.1 (Document Translations)"
PM_URL = "https://www.uscis.gov/policy-manual/volume-1-part-e-chapter-6"
PM_READ = "2026-12-22"
PM_SUMMARY = "A summary of a document prepared by a translator is unacceptable."
PM_NOTE_74 = ("“A full translation is necessary for [USCIS] to fully analyze documents submitted.” See Changes in "
              "Processing Procedures for Certain Applications and Petitions for Immigration Benefits, 59 FR 1455 (Jan. "
              "11, 1994) (rejecting public comments requesting extracts or partial translations instead of full "
              "translations).")

FOUND = "found"
NOT_FOUND = "not found in the words krokai read"
NOT_READ = "not read"

# ------------------------------------------------------------------------------------------ D3: the statement reader
_STEMS = {"accuracy": (re.compile(r"(?i)\bcomplet"), re.compile(r"(?i)\baccura")),
          "competence": (re.compile(r"(?i)\bcompeten"), re.compile(r"(?i)\btranslat"))}
# Words a certificate uses in their place - NOT the rule's words: «true and correct», «fluent» read «not found», and the
# line names what the certificate does say (K378b D3: LG4, O6-3, MI3; O7-3's acceptance of «true and correct» refused).
_NEAR = {"accuracy": re.compile(r"(?i)\btrue and (?:correct|accurate)\b|\bfaithful\w*|\baccura\w*|\bcomplet\w*|"
                                r"\bcorrect\b"),
         "competence": re.compile(r"(?i)\bfluen\w*|\bproficien\w*|\bnative speaker\b|\bqualified\b|\bcompeten\w*|"
                                  r"\b(?:certified|sworn|professional) translator\b")}
# K378c's real measurement (D15, a copy of a real matter, 2 distinct certificates): both read «true, accurate and
# complete» (accuracy found) and said «certified translator», «degree in Translation», «fluent in both Russian and
# English» - never «competent»: competence «not found» was TRUE on both (0 false); one PDF's layer broke «f luent».
# A found sentence that also says «not» or names the rule stays FOUND and carries a flag: flipping it to «not found»
# would send an agent to rewrite the certificate (K378b D3: HY3, GL8, MI3; EM8, LG4, DS7, CX3 refused). «No.» before a
# number is a document number, not a negation.
_NEG = re.compile(r"(?i)\b(?:not|never|cannot|unable)\b|n't\b|\bno\b(?!\.?\s*\d)")
_RULE_NAMED = re.compile(r"(?i)\b8\s*C\.?\s*F\.?\s*R\b|\b103\.2\b")
# A sentence ends at . ! ? before a capital or a quotation mark - «8 C.F.R. § 103.2» stays one sentence.
_SENT = re.compile("(?<=[.!?])\\s+(?=[A-Z\"\u201c\u00ab(])")
SENTENCE_MAX = 500          # a «sentence» longer than this is a table or a form run together: left to the line windows
CUT = 160                   # the matched sentence is printed cut here
LETTERS_MIN = 20            # fewer letters than this: krokai read no words (a scan, a picture page, an empty layer)
FLAG_WORDS = {"negation": "the sentence also says not / no / never",
              "rule": "the sentence names the rule (8 C.F.R. / 103.2) - it may quote it"}
NAMES = {"accuracy": "complete-and-accurate", "competence": "competent-to-translate"}


def _letters(text):
    return sum(1 for c in text or "" if c.isalpha())


def _units(text):
    """The certificate's sentences (a paragraph's lines joined), then each two consecutive non-empty lines - a table's
    or a form's cells (K378b D3: one sentence or a two-line window)."""
    out = []
    for para in re.split(r"\n\s*\n", text):
        flat = re.sub(r"\s+", " ", para).strip()
        out += [s.strip() for s in _SENT.split(flat) if s.strip() and len(s.strip()) <= SENTENCE_MAX]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    out += [a + " " + b for a, b in zip(lines, lines[1:])]
    return out


def _cut(s):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= CUT else s[:CUT - 1].rstrip() + "…"


def statements(text, why=""):
    """D3: {"accuracy": {...}, "competence": {...}} over the certificate's OWN words `text` - never a translation body,
    never a petition. Each: «state» FOUND (+ «sentence», cut at CUT, and «flags»), NOT_FOUND (+ «near»: the words the
    certificate uses instead, at most three, as they stand) or NOT_READ (+ «why»). The stems: accuracy = complet* AND
    accura*, competence = competen* AND translat*, in one sentence or a two-line window; no certifying verb is asked (a
    verb in the sentence before gave a false «not found» - K378b D3, EM8 / GK3 / DS7 refused)."""
    text = text or ""
    out = {}
    if _letters(text) < LETTERS_MIN:
        why = why or "krokai read no words in it (a scan, a picture page or an empty text layer) - a person reads it"
        return {k: {"state": NOT_READ, "why": why} for k in _STEMS}
    units = _units(text)
    for k, (a, b) in _STEMS.items():
        hit = next((u for u in units if a.search(u) and b.search(u)), None)
        if hit:
            out[k] = {"state": FOUND, "sentence": _cut(hit),
                      "flags": [f for f, rx in (("negation", _NEG), ("rule", _RULE_NAMED)) if rx.search(hit)]}
            continue
        near = []
        for m in _NEAR[k].finditer(text):
            w = re.sub(r"\s+", " ", m.group(0))
            if w.lower() not in [x.lower() for x in near]:
                near.append(w)
        out[k] = {"state": NOT_FOUND, "near": near[:3]}
    return out


# ------------------------------------------------------------------------------------------ D4: machine-made markers
EDGE = 1000                 # a generic self-description counts only this close to a translation's start or end
# (the words, where they count, the source and its read day). A vendor line counts anywhere in the translation or its
# certificate; a generic self-description only at a translation's edges (a translated article may be ABOUT machine
# translation) and anywhere in a certificate (K378b D4: GL9, O6-4). Each source was re-opened with a raw reader before
# its entry shipped (K378b HY U3: a model's fetch had invented requirements); «Translated by DeepL», named by six design
# voices, was dropped - no page read holds it.
MARKERS = (
    (r"Machine Translated by Google", "anywhere",
     "https://cloud.google.com/translate/docs/reference/rest/v3/projects.locations/translateDocument - "
     "customizedAttribution: «If not provided, the default is `Machine Translated by Google`»", "2026-12-18"),
    (r"Translated with (?:www\.)?DeepL", "anywhere",
     "a line naming DeepL in published text, e.g. https://www.amub-ulb.be/media/153/display («Translated with "
     "DeepL.com (free version)»); no page of DeepL's own was found", "2026-12-18"),
    (r"machine[- ]translat\w*", "edges", "krokai's list: the text describing itself", "2026-12-18"),
    (r"translated automatically|automatically translated|automated translation", "edges",
     "krokai's list: the text describing itself", "2026-12-18"),
    (r"not reviewed by a (?:human )?translator", "edges", "krokai's list: the text describing itself", "2026-12-18"),
)
_MARKERS = [(re.compile(r"(?i)\b" + rx), where) for rx, where, _src, _day in MARKERS]
# «no machine translation was used», «this is not a machine translation» (K378b D4: DS8)
_MARK_NEG = re.compile(r"(?i)\b(?:no|not|never|without)\b|n't\b")


def markers(text, edges_only=True):
    """D4: the machine-made markers in `text`, each once, as the text spells them. `edges_only` (a translation): a
    generic self-description counts only in the first and last EDGE characters; False (a certificate): anywhere."""
    text = text or ""
    found, spans = [], []
    for rx, where in _MARKERS:
        for m in rx.finditer(text):
            if where == "edges" and edges_only and EDGE <= m.start() and m.end() <= len(text) - EDGE:
                continue
            if any(a <= m.start() < b for a, b in spans):     # inside a vendor line already named («Machine
                continue                                       # Translated by Google» is not two markers)
            before = re.split(r"[.!?\n]", text[max(0, m.start() - 80):m.start()])[-1]
            if _MARK_NEG.search(before):
                continue
            w = re.sub(r"\s+", " ", m.group(0))
            if w.lower() not in [x.lower() for x in found]:
                found.append(w)
                spans.append((m.start(), m.end()))
            break
    return found


# ------------------------------------------------------------------------------- D5: a certificate inside its translation
_PAGES = re.compile(r"(?i)^\s*(?:(\d+)\s*(?:-\s*(\d+|last))?|(last))\s*$")


def parse_pages(spec):
    """(the spec in one spelling, "") - «N», «N-M», «N-last» or «last» - or (None, why)."""
    m = _PAGES.match(spec or "")
    if not m:
        return None, "--certificate-pages takes N, N-M, N-last or last (the certificate's pages in the PDF), not %r" % (
            spec,)
    if m.group(3):
        return "last", ""
    a, b = int(m.group(1)), (m.group(2) or "").lower()
    if a < 1 or (b and b != "last" and int(b) < a):
        return None, "--certificate-pages %r: pages count from 1, and a range runs forward" % (spec,)
    return ("%d-%s" % (a, b) if b else "%d" % a), ""


def page_numbers(spec, n):
    """The 1-based page numbers `spec` names in a document of `n` pages, or None when it names a page past the end."""
    s, _why = parse_pages(spec)
    if not s or n < 1:
        return None
    if s == "last":
        return [n]
    a, _, b = s.partition("-")
    lo, hi = int(a), (n if b == "last" else int(b) if b else int(a))
    return list(range(lo, hi + 1)) if hi <= n else None


def pdf_page_count(path):
    from .readers import _page_count
    return _page_count(path)


def _pdf_pages(path, spec):
    from . import _pdfengine
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return "", "no PDF engine (PyMuPDF) to read its pages"
    try:
        d = fitz.open(path)
        try:
            nums = page_numbers(spec, d.page_count)
            if nums is None:
                return "", "its pages %s are not in the file (%d page(s))" % (spec, d.page_count)
            return "\n\n".join(d[i - 1].get_text() for i in nums), ""
        finally:
            d.close()
    except Exception as exc:                                                          # noqa: BLE001 - advisory
        return "", "its pages could not be read (%s)" % type(exc).__name__


def certificate_text(path, pages=None, cache_dir=None, inside=False):
    """(text, why) - the certificate's own words: the file `path`, or its pages `pages` when the certificate stands
    inside the translation (`inside`). `why` is not empty when krokai read none (K378b D5: the pages are REQUIRED then -
    the whole file would read the translation's words as the certificate's)."""
    from .readers import IMAGE_EXT, read_any
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXT:
        return "", "an image file - krokai reads no words in it; a person reads it"
    if inside and not pages:
        return "", ("the certificate stands inside the translation and its pages are not recorded - krokai cannot tell "
                    "its words from the translation's")
    if pages:
        if ext != ".pdf":
            return "", "pages are read in a PDF only"
        return _pdf_pages(path, pages)
    try:
        return read_any(path, cache_dir) or "", ""
    except Exception as exc:                                                          # noqa: BLE001 - advisory
        return "", "it could not be read (%s)" % type(exc).__name__


# --------------------------------------------------------------------- D6: one home for «is this certificate recorded»
def _abs(p, root):
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(root, p))


def certificates(live, root):
    """{the certificate file's key (normcase, absolute): [the derive lines naming it, in record order]} - one function
    for every reader of the record (K378b D6: `evidence.scan`'s covered set and TRANSLATIONS rows, `requests`' links)."""
    out = {}
    for e in live.values():
        if e.get("event") == "derive" and e.get("certificate"):
            out.setdefault(os.path.normcase(_abs(e["certificate"], root)), []).append(e)
    return out


def _sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def certificate_state(e, root, sha=None):
    """«» (no certificate on the derive line `e`), «ok», «changed» or «missing» - the certificate file now against the
    sha256 its line took. `sha`: the caller's memoized hash (`evidence.scan`'s)."""
    cert = e.get("certificate")
    if not cert:
        return ""
    p = _abs(cert, root)
    if not os.path.isfile(p):
        return "missing"
    return "ok" if (sha or _sha256)(p) == (e.get("certificate_sha256") or "") else "changed"


_MEMO = {}


def reading(e, root, cache_dir=None, state=None, sha=None):
    """What krokai read about the translation on derive line `e`: {certificate_state, certificate_pages, statements,
    markers}. Statements only for a certificate whose bytes are the recorded ones; memoized per (sha256, pages) for the
    run (K378b D3: like `lookalike_pages`)."""
    st = certificate_state(e, root, sha) if state is None else state
    pages = e.get("certificate_pages") or ""
    out = {"certificate_state": st, "certificate_pages": pages, "statements": {}, "markers": []}
    tp = _abs(e["path"], root)
    key = ("t", e.get("sha256"), os.path.normcase(tp))
    if key not in _MEMO:
        text, _why = certificate_text(tp, None, cache_dir) if os.path.isfile(tp) else ("", "")
        _MEMO[key] = [{"words": w, "in": "translation"} for w in markers(text, edges_only=True)]
    out["markers"] = list(_MEMO[key])
    if st == "ok":
        cp = _abs(e["certificate"], root)
        inside = os.path.normcase(cp) == os.path.normcase(tp)
        key = ("c", e.get("certificate_sha256"), pages, inside)
        if key not in _MEMO:
            text, why = certificate_text(cp, pages, cache_dir, inside=inside)
            _MEMO[key] = (statements(text, why), markers(text, edges_only=False))
        out["statements"] = _MEMO[key][0]
        out["markers"] += [{"words": w, "in": "certificate"} for w in _MEMO[key][1]
                           if w.lower() not in [x["words"].lower() for x in out["markers"]]]
    return out


def flags(t):
    """The facts of one translation row (`evidence.scan`'s «translations») the filing decision counts: record facts
    first (no_certificate, certificate_changed, certificate_gone - the ones that gate), then the readings."""
    st = t.get("certificate_state") or ""
    out = []
    if not t.get("certificate"):
        out.append("no_certificate")
    elif st == "changed":
        out.append("certificate_changed")
    elif st == "missing":
        out.append("certificate_gone")
    sts = t.get("statements") or {}
    for k in ("accuracy", "competence"):
        s = (sts.get(k) or {}).get("state")
        if s == NOT_FOUND:
            out.append(k + "_not_found")
        elif s == NOT_READ and "not_read" not in out:
            out.append("not_read")
    if t.get("markers"):
        out.append("marker")
    return _with_stated(out, t)


def _with_stated(out, t):
    """K378f (D12): what a person STATED against the rule - a partial translation, a machine one no person revised -
    goes right after the record facts that gate; «not stated» is no flag (the decision line never names it)."""
    stated = (["scope_partial"] if (t.get("scope") or "") == "partial" else []) + \
        (["method_machine"] if (t.get("method") or "") == "machine" else [])
    n = len([f for f in out if f in GATE])
    return out[:n] + stated + out[n:]


GATE = ("no_certificate", "certificate_changed", "certificate_gone")

# --------------------------------------------------------------------------------------------- the words, one home
# K378e: one command - `--re-record` takes the translation's own line back (a `delete` line) and writes the new derive
# line; before it the route was «move the file out, delete, put it back, derive» (K378c)
GATE_DO = ("record the translator's certificate on the translation's derive line: `krokai evidence derive <translation> "
           "--from <original> --kind translation --certificate <its certificate> --re-record --apply` (--re-record takes "
           "the translation's own line back first; the file stays where it is); a certificate file that changed or is "
           "gone: restore its bytes, or record the translation again the same way")


def _state_words(t):
    st = t.get("certificate_state") or ""
    return {"ok": "bytes ok", "changed": "CHANGED since recorded", "missing": "GONE"}.get(st, st)


def _statement_words(t):
    sts = t.get("statements") or {}
    if not sts:
        return ""
    bits = []
    for k in ("accuracy", "competence"):
        s = sts.get(k) or {}
        w = "%s %s" % (NAMES[k], s.get("state") or "?")
        if s.get("flags"):
            w += " (%s)" % "; ".join(FLAG_WORDS.get(f, f) for f in s["flags"])
        if s.get("near"):
            w += " (it says «%s»)" % "», «".join(s["near"])
        bits.append(w)
    nr = [s.get("why") for s in sts.values() if s.get("state") == NOT_READ and s.get("why")]
    return "; statements: " + ", ".join(bits) + (" - %s" % nr[0] if nr else "")


def cert_cell(t):
    """`evidence` TRANSLATIONS: the certificate cell (K378b D9 - «ok» was the bytes' word only, now «bytes ok»), the
    statements, a shared certificate's count and the markers."""
    s = _cert_base(t)
    if t.get("certificate"):
        if (t.get("shared") or 1) > 1:
            s += "; one certificate file named by %d translations%s" % (
                t["shared"], (" - its first line «%s»" % t["first_line"]) if t.get("first_line") else "")
        s += _statement_words(t)
    if t.get("markers"):
        s += "; machine-translation marker: %s" % ", ".join("«%s» (%s)" % (m["words"], m["in"]) for m in t["markers"])
    return s


def first_line(path, cache_dir=None, limit=100):
    """A shared certificate's first non-empty line, cut - never a document name matched from the record (K378b D5)."""
    text, _why = certificate_text(path, None, cache_dir)
    for ln in text.splitlines():
        if ln.strip():
            return _cut(ln.strip())[:limit]
    return ""


def filing_words(c):
    """The decision line's words after «N in translations» (K378b D7) - counts of the passes in translations by what the
    record and the certificate's words show; «» when nothing is to name. Never «no certified translation» (a legal
    characterization - HY5)."""
    c = c or {}
    parts = []
    for k, w in (("no_certificate", "%d with no certificate file recorded"),
                 ("certificate_changed", "%d whose certificate file changed since it was recorded"),
                 ("certificate_gone", "%d whose certificate file is gone"),
                 ("scope_partial", "%d stated PARTIAL on its derive line"),                       # K378f (D12)
                 ("method_machine", "%d stated machine-made, no person revised it"),
                 ("accuracy_not_found", "%%d whose certificate's words krokai did not find - «%s»" % ACCURACY),
                 ("competence_not_found", "%%d whose certificate's words krokai did not find - «%s»" % COMPETENCE),
                 ("not_read", "%d whose certificate krokai could not read - a person reads it"),
                 ("marker", "%d with a machine-translation marker in its own words")):
        if c.get(k):
            parts.append(w % c[k])
    if not parts:
        return ""
    return " (of them: %s; %s; a person reads each)" % (", ".join(parts), RULE_CITE)


def gate_count(c):
    return sum(int((c or {}).get(k) or 0) for k in GATE)


def gate_line(c):
    """`close --filing` / `next` [9]: the record facts that gate (K378b D8), or «»."""
    n = gate_count(c)
    if not n:
        return ""
    parts = [w % c[k] for k, w in (("no_certificate", "%d with no certificate file recorded"),
                                   ("certificate_changed", "%d whose certificate file changed since it was recorded"),
                                   ("certificate_gone", "%d whose certificate file is gone")) if c.get(k)]
    return ("%d filed evidence quotation(s) pass in a translation the record holds no intact certificate for (%s) - "
            "%s asks for the translator's certification" % (n, ", ".join(parts), RULE_CITE))


def look_lines(t):
    """`requests` «🟡 to look at»: the statements and markers of a translation whose certificate bytes are ok."""
    out = []
    sts = t.get("statements") or {}
    for k in ("accuracy", "competence"):
        s = sts.get(k) or {}
        if s.get("state") == NOT_FOUND:
            out.append("its certificate's words: «%s» %s%s" % (ACCURACY if k == "accuracy" else COMPETENCE, NOT_FOUND,
                                                              (" (it says «%s»)" % "», «".join(s["near"]))
                                                              if s.get("near") else ""))
        elif s.get("state") == FOUND and s.get("flags"):
            out.append("its certificate's %s sentence: %s - a person reads it" % (NAMES[k], "; ".join(
                FLAG_WORDS.get(f, f) for f in s["flags"])))
    if any((s or {}).get("state") == NOT_READ for s in sts.values()):
        out.append("its certificate: %s - %s" % (NOT_READ, next(s.get("why") for s in sts.values()
                                                                if s.get("state") == NOT_READ)))
    if t.get("markers"):
        out.append("a machine-translation marker in its own words: %s - %s: «%s» (%s); whether this translation meets %s "
                   "is the attorney's reading of what the translator certified" % (
                       ", ".join("«%s» (%s)" % (m["words"], m["in"]) for m in t["markers"]), IFR_CITE, IFR, IFR_URL,
                       RULE_CITE))
    return out


def summary(rows, quotations=None):
    """result.json «translations» (schema krokai-translations/1, K378b D7): counts + one row per recorded translation -
    translation, original, language, certificate, its file state and pages, statements, markers, flags, and the result
    rows (indexes) whose filing pass rests on it. K378f (D12): the scope / omitted / method a person stated on the derive
    line - «» when nobody did (never read as full or human), counted as «scope_not_stated» / «method_not_stated»."""
    quotations = quotations or {}
    out = {"schema": "krokai-translations/1", "rule": {"cite": RULE_CITE, "text": RULE, "url": RULE_URL,
                                                      "read": RULE_READ},
           "policy_manual": {"cite": PM_CITE, "text": PM_SUMMARY, "footnote_74": PM_NOTE_74, "url": PM_URL,
                             "read": PM_READ},
           "translations": [], "counts": {}}
    for t in rows or ():
        fl = flags(t)
        for f in fl + [k for k, v in (("scope_not_stated", t.get("scope")), ("method_not_stated", t.get("method")))
                       if not v]:
            out["counts"][f] = out["counts"].get(f, 0) + 1
        out["translations"].append({"translation": t.get("path"), "original": t.get("original"),
                                    "language": t.get("language") or "", "certificate": t.get("certificate") or "",
                                    "certificate_state": t.get("certificate_state") or "",
                                    "certificate_pages": t.get("certificate_pages") or "",
                                    "scope": t.get("scope") or "", "omitted": t.get("omitted") or "",
                                    "method": t.get("method") or "",
                                    "statements": t.get("statements") or {}, "markers": t.get("markers") or [],
                                    "flags": fl, "quotations": sorted(quotations.get(t.get("path"), ()))})
    out["counts"]["recorded"] = len(out["translations"])
    return out


def report_md(rows, passed=None):
    """REPORT.md «## Translations» (K378b D7): the rule's words, then each recorded translation's certificate line."""
    if not rows:
        return []
    md = ["## Translations", "", "%s (%s, read %s): «%s»" % (RULE_CITE, RULE_URL, RULE_READ, RULE), "",
          "krokai reads whether the certificate is recorded with its bytes and whether the rule's two statements stand "
          "in its own words - never whether a translation is right. Its scope and method are what a person stated on "
          "its derive line - «not stated» until one does.", ""]
    if passed:
        md += ["Under filing, the passes in translations%s." % (filing_words(passed) or ": nothing to name"), ""]
    for t in rows:
        md.append("- %s -> %s (language %s; %s; %s)" % (t.get("original"), t.get("path"),
                                                        t.get("language") or "not stated", made_cell(t), cert_cell(t)))
    for n in made_notes(rows):                                                  # K378f (D12): the source words, once
        md += ["", n[:1].upper() + n[1:]]
    if any(set(flags(t)) & set(GATE) for t in rows):
        md += ["", "What to do: " + GATE_DO + "."]
    return md + [""]


# ------------------------------------------------------------- D12: scope and method - a person's statements (K378f)
# 🔴 K378f (K378b D12, 2026-12-22). A translation's record said what it was made from and which certificate names it -
# never whether it is complete, nor whether a machine made it: 8 C.F.R. § 103.2(b)(3) asks for «a full English language
# translation», and the Policy Manual calls a translator's summary unacceptable (PM_SUMMARY). A person now STATES both
# on the derive line - `--scope full | partial` (`--omitted <words>`: what a partial one leaves out) and `--method
# machine | machine-revised | human` - new OPTIONAL fields on the known `derive` event (K378b V3: an older krokai reads
# them; measured on 0.34.0). Unstated, each reads «not stated» on every surface - never «full», never «by a person»:
# silence is not completeness (EM3, O7-11; O6-2's «full by default» refused). No «summary» value (O7-2): a summary is no
# translation. Who translated is NOT recorded - neither a name nor a role (GL6; CX2, GK2, MI2, LG2, O7-2 refused): it
# invites a bar the rule does not hold. The filing decision names what a person STATED against the rule (`flags`:
# a partial translation, a machine one no person revised); «not stated» stays on `evidence`, REPORT.md and result.json,
# never in the decision line - the certificate's «complete and accurate» (D3) is the rule's own statement of
# completeness, and a line on every translation recorded before these fields existed would push an agent to state
# «full» in bulk to make it go (D16). A statement is the derive line's - its `by` and `at` are the person's.
SCOPES = ("full", "partial")
METHODS = ("machine", "machine-revised", "human")
SCOPE_WORDS = {"full": "scope stated full", "partial": "scope stated PARTIAL"}
METHOD_WORDS = {"machine": "stated machine-made, no person revised it",
                "machine-revised": "stated machine-made, revised by a person", "human": "stated made by a person"}
SCOPE_NOT = "scope not stated"
METHOD_NOT = "method not stated"


def made_cell(t):
    """`evidence` TRANSLATIONS, REPORT.md and `derive`'s own line: the scope and method a person stated on the derive
    line `t` (a scan row or the line itself) - «not stated» when nobody did; a value this krokai does not know (a newer
    krokai's, a hand edit) shown as written, never read as one it knows."""
    sc, om, me = (str(t.get(k) or "").strip() for k in ("scope", "omitted", "method"))
    if not sc:
        s = SCOPE_NOT
    elif sc in SCOPE_WORDS:
        s = SCOPE_WORDS[sc]
        if sc == "partial":
            s += (" - leaves out «%s»" % _cut(om)) if om else " - what it leaves out not stated"
    else:
        s = "scope «%s» (not a value this krokai reads)" % _cut(sc)
    m = METHOD_WORDS.get(me) or (("method «%s» (not a value this krokai reads)" % _cut(me)) if me else METHOD_NOT)
    return "%s, %s" % (s, m)


def made_notes(rows):
    """The source words, ONCE under a list that holds a translation stated partial (the rule and the Policy Manual's
    Section E.1 with its footnote 74) or machine-made with no person's revision (the IFR's preamble)."""
    rows = list(rows or ())
    out = []
    if any(str(t.get("scope") or "").strip() == "partial" for t in rows):
        out.append("a translation stated PARTIAL: %s asks for «a full English language translation»; %s (%s, read %s): "
                   "«%s» Its footnote 74: «%s»" % (RULE_CITE, PM_CITE, PM_URL, PM_READ, PM_SUMMARY, PM_NOTE_74))
    if any(str(t.get("method") or "").strip() == "machine" for t in rows):
        out.append("a translation stated machine-made with no person's revision: %s (%s): «%s» - whether it meets %s is "
                   "the attorney's reading of what the translator certified" % (IFR_CITE, IFR_URL, IFR, RULE_CITE))
    return out


# ------------------------------------------------------------------- D13: a fact sliced from a translation (K378g)
# 🔴 K378g (2026-12-22, K378b D13): a fact `facts add` sliced from a translation read on `check`'s REPORT.md, `petition
# status` and `card` exactly like a fact sliced from the client's own document - nothing beside it said the words are a
# translator's English, of which original, or whether the certificate 8 C.F.R. § 103.2(b)(3) ties a translation's use to
# is recorded and intact (measured on the K378 probe matter at b2eca14: four facts sliced from four translations, one with
# no certificate, read 🟢 SUPPORTED with no word of it; `facts add` took a certificate's own words and krokai's text copy
# as sources). One wording, here, for every fact surface: the original, the certificate's RECORD state (`cert_cell`'s
# words) and what a person STATED against the rule - partial, machine-made with no person's revision (D7's two; «not
# stated» is never named, as in the decision line). The readings (the two statements, the markers) stay on `evidence` and
# `check`'s decision: they read the certificate's text; a fact surface reads the record only.
_SHA_MEMO = {}


def _sha_memo(p):
    """The file's sha256, once per (path, size, mtime) in a run - a certificate several facts rest on is hashed once."""
    st = os.stat(p)
    key = (os.path.normcase(p), st.st_size, st.st_mtime_ns)
    if key not in _SHA_MEMO:
        _SHA_MEMO[key] = _sha256(p)
    return _SHA_MEMO[key]


def _cert_base(t):
    """«certificate: none recorded», or «certificate: <path>[ pages N], bytes ok | CHANGED since recorded | GONE»."""
    if not t.get("certificate"):
        return "certificate: none recorded"
    return "certificate: %s%s, %s" % (t["certificate"], " pages %s" % t["certificate_pages"]
                                      if t.get("certificate_pages") else "", _state_words(t))


def fact_translation(e, root, live=None):
    """What every fact surface says about a fact sliced from the translation on derive line `e` (the evidence record's
    line, read by the CALLER - this leaf never imports `evidence`): {original, certificate, certificate_pages,
    certificate_state, scope, method, words}. `live`: the record's live lines, to name the original where it stands now
    (by the sha256 its line names, `of`); without it, or with that original gone from the record, the path the line
    took (`of_path`). Only the certificate is hashed - once per run (`_sha_memo`)."""
    of = e.get("of") or ""
    here = sorted(x.get("path") for x in (live or {}).values() if of and x.get("sha256") == of and x.get("path"))
    orig = here[0] if here else (e.get("of_path") or "the original of sha256 %s" % of[:12])
    t = {"certificate": e.get("certificate") or "", "certificate_pages": e.get("certificate_pages") or "",
         "certificate_state": certificate_state(e, root, _sha_memo) if e.get("certificate") else ""}
    sc, me = str(e.get("scope") or "").strip(), str(e.get("method") or "").strip()
    stated = ([SCOPE_WORDS["partial"]] if sc == "partial" else []) + \
        ([METHOD_WORDS["machine"]] if me == "machine" else [])
    return dict(t, original=orig, scope=sc, method=me,
                words="; ".join(["a translation of %s" % orig, _cert_base(t)] + stated))


def fact_concern(ft):
    """A fact surface names the fact as a line to read (never a verdict) when the translation it rests on has no intact
    certificate recorded, or a person stated it partial or machine-made with no person's revision."""
    return ft["certificate_state"] != "ok" or ft["scope"] == "partial" or ft["method"] == "machine"


# ------------------------------------------------------------------------------------ D10: the language of a document
# 🔴 K378d (K378b D10, 2026-12-18). krokai told a document's need for a translation from its letters alone: a Cyrillic
# text was named, a Spanish or French one never (`twins.LATIN_NOTE`), a scan never - measured on the K378 probe matter
# (A-2 Spanish, A-9 French: on no list). A person now STATES the language of an original - `krokai evidence add <file>
# --language es` (on its intake line, or a `language` line for a file recorded already) - and krokai records the
# statement with its line and time. The letters stay a hint: they open the question and never close it, and a statement
# never closes it alone either - «en» on a text whose letters are mostly not Latin (or a page of LATIN LOOK-ALIKES), or
# «zxx» on a text that holds words, is named as a contradiction a person reads (an agent can state «en» on every file to
# make a list go - ten design voices). krokai names; it never chooses. Several codes for a document in several
# languages (`ru,en`): any code but «en» asks for a translation - 8 C.F.R. § 103.2(b)(3) asks one of «any document
# containing foreign language». The codes: ISO 639-1 (two letters), or a three-letter ISO 639-2 / 639-3 code for a
# language with no two-letter one; «zxx» (ISO 639-2: no linguistic content) for a file with no words - a photo, a chart.
# The table below is the Library of Congress's ISO 639-2 list (the registration authority's file, `ISO639_URL`, read
# 2026-12-18, 487 rows, sha256 42b71885e4dc8855…), turned into this string by a script - never typed: each entry is the
# two-letter code, its three-letter code(s) (bibliographic/terminologic) and its first English name, lower case.
ISO639_URL = "https://www.loc.gov/standards/iso639-2/ISO-639-2_utf-8.txt"
ISO639_READ = "2026-12-18"
ENGLISH = "en"
NO_WORDS = "zxx"
_ISO639 = ("aa aar afar|ab abk abkhazian|ae ave avestan|af afr afrikaans|ak aka akan|am amh amharic|"
            "an arg aragonese|ar ara arabic|as asm assamese|av ava avaric|ay aym aymara|az aze azerbaijani|"
            "ba bak bashkir|be bel belarusian|bg bul bulgarian|bi bis bislama|bm bam bambara|bn ben bengali|"
            "bo tib/bod tibetan|br bre breton|bs bos bosnian|ca cat catalan|ce che chechen|ch cha chamorro|"
            "co cos corsican|cr cre cree|cs cze/ces czech|cu chu church slavic|cv chv chuvash|cy wel/cym welsh|"
            "da dan danish|de ger/deu german|dv div divehi|dz dzo dzongkha|ee ewe ewe|"
            "el gre/ell modern greek (1453-)|en eng english|eo epo esperanto|es spa spanish|et est estonian|"
            "eu baq/eus basque|fa per/fas persian|ff ful fulah|fi fin finnish|fj fij fijian|fo fao faroese|"
            "fr fre/fra french|fy fry western frisian|ga gle irish|gd gla gaelic|gl glg galician|gn grn guarani|"
            "gu guj gujarati|gv glv manx|ha hau hausa|he heb hebrew|hi hin hindi|ho hmo hiri motu|hr hrv croatian|"
            "ht hat haitian|hu hun hungarian|hy arm/hye armenian|hz her herero|"
            "ia ina interlingua (international auxiliary language association)|id ind indonesian|"
            "ie ile interlingue|ig ibo igbo|ii iii sichuan yi|ik ipk inupiaq|io ido ido|is ice/isl icelandic|"
            "it ita italian|iu iku inuktitut|ja jpn japanese|jv jav javanese|ka geo/kat georgian|kg kon kongo|"
            "ki kik kikuyu|kj kua kuanyama|kk kaz kazakh|kl kal kalaallisut|km khm central khmer|kn kan kannada|"
            "ko kor korean|kr kau kanuri|ks kas kashmiri|ku kur kurdish|kv kom komi|kw cor cornish|ky kir kirghiz|"
            "la lat latin|lb ltz luxembourgish|lg lug ganda|li lim limburgan|ln lin lingala|lo lao lao|"
            "lt lit lithuanian|lu lub luba-katanga|lv lav latvian|mg mlg malagasy|mh mah marshallese|"
            "mi mao/mri maori|mk mac/mkd macedonian|ml mal malayalam|mn mon mongolian|mr mar marathi|"
            "ms may/msa malay|mt mlt maltese|my bur/mya burmese|na nau nauru|nb nob norwegian bokmål|"
            "nd nde north ndebele|ne nep nepali|ng ndo ndonga|nl dut/nld dutch|nn nno norwegian nynorsk|"
            "no nor norwegian|nr nbl south ndebele|nv nav navajo|ny nya chichewa|oc oci occitan (post 1500)|"
            "oj oji ojibwa|om orm oromo|or ori oriya|os oss ossetian|pa pan panjabi|pi pli pali|pl pol polish|"
            "ps pus pushto|pt por portuguese|qu que quechua|rm roh romansh|rn run rundi|ro rum/ron romanian|"
            "ru rus russian|rw kin kinyarwanda|sa san sanskrit|sc srd sardinian|sd snd sindhi|"
            "se sme northern sami|sg sag sango|si sin sinhala|sk slo/slk slovak|sl slv slovenian|sm smo samoan|"
            "sn sna shona|so som somali|sq alb/sqi albanian|sr srp serbian|ss ssw swati|st sot sotho, southern|"
            "su sun sundanese|sv swe swedish|sw swa swahili|ta tam tamil|te tel telugu|tg tgk tajik|th tha thai|"
            "ti tir tigrinya|tk tuk turkmen|tl tgl tagalog|tn tsn tswana|to ton tonga (tonga islands)|"
            "tr tur turkish|ts tso tsonga|tt tat tatar|tw twi twi|ty tah tahitian|ug uig uighur|uk ukr ukrainian|"
            "ur urd urdu|uz uzb uzbek|ve ven venda|vi vie vietnamese|vo vol volapük|wa wln walloon|wo wol wolof|"
            "xh xho xhosa|yi yid yiddish|yo yor yoruba|za zha zhuang|zh chi/zho chinese|zu zul zulu")
_CODE = re.compile(r"[a-z]{2,3}")
_SUBTAG = re.compile(r"([a-z]{2,3})[-_][a-z0-9_-]+")


def _iso_tables():
    two, three, names = {}, {}, {}
    for ent in _ISO639.split("|"):
        a2, a3, name = ent.split(" ", 2)
        two[a2] = name
        for c in a3.split("/"):
            three[c] = a2
        names.setdefault(name, a2)
    return two, three, names


_TWO, _THREE, _NAMES = _iso_tables()
CODES_HELP = ("a language code - two letters (ISO 639-1: en, ru, es, uk, zh), three for a language with no two-letter "
              "code (hmn); several for a document in several languages (ru,en); zxx for a file with no words")


def _code_why(c):
    """Why `c` is not a language code krokai records, or None."""
    if c in _NAMES:
        return "«%s» is a language's name - its code: %s" % (c, _NAMES[c])
    m = _SUBTAG.fullmatch(c)
    if m:
        return ("«%s»: the language alone - %s (krokai records a language, never a region or a script)"
                % (c, _THREE.get(m.group(1), m.group(1))))
    if not _CODE.fullmatch(c):
        return "«%s» is no language code: %s" % (c, CODES_HELP)
    if len(c) == 2:
        return None if c in _TWO else ("«%s» is no ISO 639-1 language code - a country's code is not its language's "
                                       "(the list: %s)" % (c, ISO639_URL))
    if c in _THREE:
        return "«%s» has a two-letter code: use %s" % (c, _THREE[c])
    if c == "und":
        return ("«und» (undetermined) states nothing - leave the language unstated: krokai keeps the file on its list "
                "until a person reads it")
    if c == "mul":
        return "«mul» (several languages) - name each one: ru,en"
    return None


def parse_codes(spec):
    """(codes, None) or (None, why) for `--language`: «ru», «ru,en» for a document in two languages - lower case, in
    the order given, each once. A language's name, a region or script subtag, a three-letter code of a language that
    has a two-letter one («eng»), a two-letter word that is no ISO 639-1 code («ua») are refused with what to write."""
    raw = [c.strip().lower() for c in str(spec or "").replace(";", ",").split(",")]
    raw = [c for c in raw if c]
    if not raw:
        return None, "--language takes %s" % CODES_HELP
    out = []
    for c in raw:
        why = _code_why(c)
        if why:
            return None, why
        if c not in out:
            out.append(c)
    if NO_WORDS in out and len(out) > 1:
        return None, "«zxx» says the file holds no words - it stands alone, never beside a language"
    return out, None


def stated(e):
    """(codes, line, at) - a person's statement of an ORIGINAL's language on its record entry (`evidence.fold`'s live
    entry): its intake line's `language`, or the last `language` line; ([], None, "") when none. A derived file's
    `language` is its original's (the derive line says what it was translated from) - never a statement about it."""
    if not e or e.get("event") != "add" or not e.get("language"):
        return [], None, ""
    return ([c for c in str(e["language"]).split(",") if c], e.get("language_line") or e.get("_first"),
            e.get("language_at") or e.get("at") or "")


def need(codes, text, look=False):
    """(needs, how, doubt) for an original: `needs` puts it on NEEDS A TRANSLATION (`krokai evidence text`) and «to
    finish» (`krokai requests`) until a translation is recorded - a code other than «en» / «zxx» stated, or (stated or
    not) letters mostly not Latin, or a page of LATIN LOOK-ALIKES (`look`); `how` says which; `doubt` names a statement
    the letters contradict - it closes nothing."""
    from .readers import non_latin
    hint = ("its letters are mostly not Latin" if non_latin(text) else
            "its text layer reads as look-alikes - the page is probably in another script" if look else "")
    if [c for c in codes if c not in (ENGLISH, NO_WORDS)]:
        return True, "its language is stated: %s" % ",".join(codes), ""
    if not codes:
        return bool(hint), hint, ""
    if hint:
        return True, hint, ("stated «%s», but %s - a statement does not close it; a person reads the page"
                            % (",".join(codes), hint))
    n = _letters(text)
    if NO_WORDS in codes and n >= LETTERS_MIN:
        return False, "", ("stated «zxx» (no words), but krokai reads %d letters in it - a person states its language"
                           % n)
    return False, "", ""


# ------------------------------------------------------------------------------ K378e (D11): taken in as originals
# 🔴 K378e (K378b D11): a translation taken in with `krokai evidence add` is, to the record, an ORIGINAL - its passes
# count as the client's own document in the filing decision, no certificate is asked of it, and nothing told the team
# (the K378 probe's A-8). `evidence.unlinked` finds such files from the record and the names alone; these are the words
# every surface prints for them (`evidence`, `evidence text`, `requests`, the filing decision, `next` [12]). krokai
# never writes the link: the command is a person's. `--re-record` takes the file's own line back with a `delete` line
# and writes the `derive` line - two events an older krokai reads as they are (measured on 0.34.0 by K378e); a new
# event type would read as a damaged record there (K378b V3, K378d for `language`).
UNLINKED_TITLE = "RECORDED AS ORIGINALS, READ AS TRANSLATIONS"
UNLINKED_NOTE = ("krokai counts each as an original - its passes as the client's own document, no certificate asked of "
                 "it - until it is recorded as derived; the file stays where it is")


def _arg(p):
    return '"%s"' % p if " " in p and not p.startswith("<") else p      # a placeholder stays as the other routes print it


def unlinked_command(row):
    """The command that records one `evidence.unlinked` row as derived. The original is filled only when the row's
    exhibit id names exactly one recorded original (K378b DS11, GL12); `--language` is left out when a person stated
    the original's one language (`derive` takes it); a placeholder stands only for what a person supplies."""
    orig = row.get("original") or "<its original>"
    if row.get("kind") == "certificate":
        return ("krokai evidence derive <its translation> --from %s --kind translation --certificate %s --re-record "
                "--apply" % (_arg(orig), _arg(row["path"])))
    return ("krokai evidence derive %s --from %s --kind translation%s --certificate <its certificate> --re-record "
            "--apply" % (_arg(row["path"]), _arg(orig), "" if row.get("language_stated") else " --language <xx>"))


def unlinked_text(row):
    """One row's words, the same on every surface: why krokai reads it as derived, and the command."""
    return "recorded as an original (line %s) - %s: `%s`" % (row.get("line") or "?", "; ".join(row.get("why") or ()),
                                                           unlinked_command(row))


def unlinked_words(n):
    """After «N in client originals» on the filing decision line: the count stays (K378b D11, HY7, GK7 - EM12's relabel
    refused), the reason beside it."""
    if not n:
        return ""
    return (" (of them %d in a file that reads as a translation, taken in as an original - `krokai evidence` prints the "
            "command that records it as one)" % n)
