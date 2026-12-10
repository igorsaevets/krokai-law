# -*- coding: utf-8 -*-
"""The corpus: every primary source you have on disk, indexed for exact search.

🔴🔴 THE ONE RULE THAT MAKES THIS TOOL MEAN ANYTHING
----------------------------------------------------
**The corpus contains primary sources and nothing else.**

Break it and the tool keeps running, keeps printing numbers, and the numbers become flattery. A
quotation copied from your own memo into your own brief will "verify" - against your own memo. A
mistake made once **validates itself** forever after.

Measured, twice, in opposite directions:

* One analytical file had been filed inside a statutes directory. Quotations copied out of it
  verified against it. The score came out 87.2 % where the honest figure was 75.6 %.
* Nobody had checked the other side. The tool's **own archived report** had been filed into the
  drafts directory, so it was re-verifying its own output: **1 443 of 1 606 misses came from that
  single file.**

So: files are screened per FILE, not per directory, and every exclusion is printed. A wrongly
excluded statute must be visible immediately, not discovered three rounds later.
"""
from __future__ import annotations

import bisect
import fnmatch
import os
import re

from .normalize import alnum, dehyph
from .readers import (corpus_text, no_text_layer, MIN_TEXT_LAYER, text_layer, page_table,  # noqa: F401
                      pdf_text_verdict, picture_pages, page_table_facts, marker_table, zone_table,
                      decision_claim_unmet, OCR_HOW, footnote_refs, cipher_kept)

__all__ = ["Corpus", "walk", "copy_print", "COPY_SHARE", "COPY_LEN"]

# K025 - COPIES OF ONE DOCUMENT. Two files hold the same document when most of their text is the same
# and they are about as long: a second OCR run of one scan, the text extracted beside its PDF. Told
# by the text itself, never by a name (names are the user's own convention). Measured on a filed
# petition's law library (4 folders, 302 indexed files, `private` K025): with this fingerprint every
# OCR copy found shared 0.57-1.00 of its sampled 5-word shingles (13 OCR files with a copy), at a
# length ratio of 0.98-1.00; a hash-sampled census of all 4 060 overlapping pairs put 2 between 0.4
# and 0.5. The two numbers below sit on that gap, with a margin on length.
# 🔴 Compared only where one of the two is an OCR text layer (K024): between two TYPESET texts the
# same census found dated revisions of one FAQ («2021-22» vs «2022-23» academic year) and two
# renderings of one manual chapter that differ in footnote numbers - a version or a rendering, not a
# misread, and K028 owns editions. «Compare with the page image» is the right advice only for OCR.
COPY_SHARE = 0.5
COPY_LEN = 0.8
_COPY_MIN = 20             # sampled shingles on the smaller side; fewer cannot be judged
_COPY_WORD = re.compile(r"[a-z0-9]+")


def copy_print(text):
    """K025: a deterministic sample of a text's 5-word shingles - those that start at a 7-character
    token. Content-defined, so two readings of one page pick the same places; no hash, so the
    sample (and every verdict built on it) is the same in every process."""
    w = _COPY_WORD.findall(text.lower())
    return frozenset(" ".join(w[i:i + 5]) for i in range(len(w) - 4) if len(w[i]) == 7)

# A file sitting in a sources directory that is OUR analysis rather than a primary source. The rule
# used to live on the directory; it belongs on the file.
# 🔴 K091 (2026-11-27): a word of the list counts only as a WORD of the name - never inside another word.
# On a copy of a real matter's law shelf the unbounded list left out a regulation («34CFR-600.2-clock-hour-…»)
# and a BIA decision («Matter-of-Hosseinpour-…») for the «our-» inside «hour-» / «Hosseinpour-», and the
# same list drops a policy «memorandum», a statute's «footnotes», a «reporter». A stem («STRATEG», «ЗАМЕТ»,
# «рецензи») still takes any ending; an English word takes its plural. The list still drops an official
# title that USES one of its words - «Chapter 8 - Discretionary Analysis», «Chapter 6 - Adjudicative
# Review»: 9 of the 14 files it left out on that shelf. A name cannot tell those from our own analysis
# (one shelf file was «ПЕРВОИСТОЧНИК + РАЗБОР», the law with our analysis inside), so the drop stays LOUD,
# each file with its reason, and `keep_sources` in casefile.json keeps a primary source the rule caught.
# 🔴 K132 (2026-12-04): the NAME cannot tell them apart - the file's own PAGE can. The three chapters an adjustment
# petition argues discretion from are titled with list words (1.E.8 «Discretionary Analysis», 7.A.10 «Legal Analysis
# and Use of Discretion», 7.A.6 «Adjudicative Review»; 8 of the manual's 459 chapters in all), and 7.A.6 had no
# indexed copy on that shelf, so every quotation of it ended «on disk but EXCLUDED». A file the rule would leave out is
# now indexed - and listed - when every listed word of its name stands in the official title its OWN PAGE prints (the
# packs' `self_title`: a uscis.gov page's breadcrumb + heading, or its «… | USCIS» title + breadcrumb). Measured both
# ways: back in, 7 of the 9 official copies (the 2 left are 1-2 KB section snapshots with no page layout); of the
# matter's own research / review / answer files whose names carry a listed word (540), the 9 let in are copies of the
# official pages and none is our writing - the 5 of ours that NAME a chapter (a report titled with a chapter's short
# form, a review with a «source:» line) do it with a title line or a URL, which is why a title line, a short form or a
# labelled URL is not enough here. Not covered, and never was by the name rule: the official page with our notes
# added under its official name (BACKLOG K091c). A note of ours renamed «…-notes» stays out (a word outside the title).
_NOT_LETTER_BEFORE = r"(?<![^\W\d_])"
_NOT_LETTER_AFTER = r"(?![^\W\d_])"
DERIVED_DEFAULT = (_NOT_LETTER_BEFORE + r"(?:(?:ANALYS[EI]S|SUMMAR(?:Y|IES)|DIGESTS?|NOTES?|OUTLINES?|"
                   r"CHECKLISTS?|MEMOS?|BRIEFS?|REVIEWS?|DRAFTS?|REPORTS?)" + _NOT_LETTER_AFTER + r"|STRATEG|OUR-|"
                   r"РАЗБОР|АНАЛИЗ|ВЫПИСКА|СВОДКА|ЗАМЕТ|конспект|ЧЕК-ЛИСТ|СТРАТЕГИ|ПРОВЕРКА|ИТОГ|отч[её]т|бриф|"
                   r"рецензи|наш[аи]?-)")
# The reason recorded for a file whose head carries this toolkit's stamp - its own output, never a source and never
# looked into again (K091b: it quotes the drafts it checked, so its words prove nothing).
STAMPED = "stamped as this toolkit's own output"

# 🔴 K053 (2026-12-06): THE LIBRARY'S OWN INDEX IS BOOKKEEPING, NEVER A SOURCE. `krokai init` writes the index into the
# sources folder (`law/INDEX.md`, casefile.json «library_index»), and nothing above caught it: the walk indexed its rows
# as law. On a fresh matter the corpus was the one law file plus INDEX.md, a quotation of the index's own prose read
# PUNCTUATION «found in: law\INDEX.md», and a draft that quoted a row's «What it is» description as the regulation's
# words came back VERIFIED - the description someone typed graded as the rule (re-measured on the main of
# 2026-12-06). With a bank entry, `close` [6] and `library --bank` listed the index as a source no bank entry covers,
# for ever. K027 had taken it out of `library.orphans` only. Two rules, neither by a word of the name: a folder of
# law can hold a publisher's own index (EOIR publishes a topical index of its decisions, «Topics A - E» / «F - Z»),
# and wget saves any page whose address ends in «/» as «index.html» (its manual, `--default-page`). (1) The file casefile.json names is the index, whatever it holds - the
# lever for a law file saved there is the setting, never `keep_sources`. (2) A file that opens with the index's own
# heading and table is a copy of it (an old index left after the setting moved, a «… - Copy.md»).
LIBRARY_INDEX = ("the library's own index (casefile.json «library_index») - the list of what is downloaded, never a "
                 "source; a law file saved under this name: move it, or point «library_index» elsewhere")
INDEX_COPY = ("a copy of the library's own index (it opens with the index's heading and table) - the list of what is "
              "downloaded, never a source")
_INDEX_HEADING = re.compile(r"#{1,6}[ \t]*Law library index\b", re.I)
_INDEX_TABLE = re.compile(r"\|\s*Citation\s*\|\s*What it is\s*\|\s*File\s*\|", re.I)


def is_index_copy(text):
    """K053: True when `text` is the library index - its heading opens the text and its table header follows."""
    t = (text or "").lstrip(chr(0xFEFF) + " \t\r\n")
    return bool(_INDEX_HEADING.match(t) and _INDEX_TABLE.search(t[:4000]))


# Left out because they are THIS toolkit's own text - never offered as «perhaps a source» (the left-out view, the
# address twin), and `keep_sources` never brings one back.
NEVER_A_SOURCE = (STAMPED, LIBRARY_INDEX, INDEX_COPY)


def _same_file(p, target, target_key):
    """K053: is `p` the file at `target`? The spelling first; on a name that differs only in case (a case-insensitive
    disk that is not Windows, where `normcase` changes nothing), or an 8.3 alias, the disk decides."""
    if os.path.normcase(os.path.abspath(p)) == target_key:
        return True
    if os.path.basename(p).lower() != os.path.basename(target).lower() and "~" not in p:
        return False
    try:
        return os.path.samefile(p, target)
    except OSError:
        return False


def _own_title(path, drx, own_titles, cache_dir):
    """K132: ``(text or None, why)`` for a file the name rule would leave out - ``why`` says the file is a primary
    source after all: every listed word of its name stands in the official title its own page prints (`own_titles`,
    the packs' `self_title`). ``why`` is "" when no such title explains the name, and when the file cannot be read
    (the name rule's answer stands, as before K132)."""
    if own_titles is None:
        return None, ""
    found = [m.group(0) for m in drx.finditer(os.path.basename(path))]
    words = {w.lower() for w in found}
    try:
        text = corpus_text(path, cache_dir)
    except Exception:  # noqa: BLE001 - an unreadable file stays left out by its name
        return None, ""
    try:
        titles = own_titles(path, text)
    except re.error:                     # a user pack's broken pattern: no exemption, never a crash
        return text, ""
    for label, title in titles:
        if words <= {m.group(0).lower() for m in drx.finditer(title)}:
            shown = ", ".join("«%s»" % w for w in sorted(set(found), key=found.index))
            return text, "its name's %s %s the official title its own page prints - «%s», %s" % (
                shown, "is in" if len(words) == 1 else "are in", title, label)
    return text, ""

# 🔴 `.docx` was missing here until 2026-08-03, and `read_any` had dispatched it the whole time.
# So `read_docx` existed, was tested, carried a long docstring about the tables the popular
# one-liner drops - and no `.docx` in a sources folder was ever opened, because `walk()` never
# yielded one. A quotation from a decision saved as Word came back NOT_FOUND, which is this tool's
# fabrication signal. Found by a reviewer noticing that the two tuples below disagreed.
DEFAULT_EXT = (".txt", ".xml", ".md", ".html", ".htm", ".pdf", ".docx", ".doc")

# Formats whose text is EXTRACTED by an engine that can fail. For these, and only these, a very
# short result means the extraction failed rather than that the document is short. The rest of
# DEFAULT_EXT is already text and is taken at whatever length it has.
EXTRACTED_EXT = (".pdf", ".docx", ".doc")


def _extracted_format(path):
    return path.lower().endswith(EXTRACTED_EXT)


# 🔴 THE SIGNAL WAS NEVER LENGTH. IT WAS ALWAYS "DID THE DOWNLOAD FAIL".
#
# 0.6.0 stopped excluding short text sources, because a real savings clause is 71 characters and
# throwing it out made a correct quotation of it come back NOT_FOUND - this tool's fabrication
# signal. An outside reviewer immediately named the other side of that trade: a scraped
# `404 Not Found` page is also short, and indexing it means a phrase from the placeholder now
# VERIFIES. Reproduced here on 2026-08-05 - `check()` returned VERIFIED citing the placeholder.
#
# Both halves are true, so the answer is neither of the two obvious ones. Length was only ever a
# proxy for "this file is not the chapter you think you downloaded", and the thing itself is
# readable: a failed download SAYS what it is. So the test is on the CONTENT - the same principle
# that decides derived files here, and for the same reason: a rule on a file's size or its name is
# a rule about the wrong thing.
#
# Deliberately narrow. Each entry is a server or a bot wall talking, not a phrase of English that a
# statute could contain.
#
# 🔴 THIS COMMENT USED TO SAY "the test applies ONLY to sources already under the floor - so a long
# document discussing 'access denied' is untouched". That stopped being true in 0.7.1, which moved
# the call out of the length branch on purpose, and the sentence stayed - describing a safety
# property the code no longer had, in the file a reader consults to find out whether it does. The
# negative controls it cited still passed, because they exercise TIER 2, which really is bounded.
# A stale comment is not a documentation defect when it is the thing that stops you re-checking.
# TIER 1 - fires wherever it appears in a document small enough to BE an error page, and above that
# size needs a second, distinct tier-1 string. The bound lives in `looks_like_placeholder`.
_PLACEHOLDER_RE = re.compile(
    r"(?i)(?:\b40[0-9]\s+(?:not\s+found|forbidden|bad\s+request|unauthorized)\b"
    r"|\b50[0-9]\s+(?:internal\s+server\s+error|service\s+unavailable|bad\s+gateway)\b"
    r"|\bthe\s+requested\s+(?:url|page|resource)\b[^.]{0,80}?\b(?:was\s+)?not\s+(?:be\s+)?found\b"
    r"|\byou\s+(?:do\s+not|don't)\s+have\s+permission\s+to\s+(?:access|view|open|see)\b"
    r"|\benable\s+javascript\b|\bjavascript\s+is\s+(?:required|disabled)\b"
    r"|\bjust\s+a\s+moment\b|\bchecking\s+your\s+browser\b"
    r"|\bverify\s+you\s+are\s+(?:a\s+)?human\b|\bare\s+you\s+a\s+robot\b"
    r"|\bunusual\s+traffic\b|\brate\s*limit\s+exceeded\b"
    r"|\bloading\s+document\b|\bplease\s+wait\s+while\b|\bthis\s+page\s+has\s+moved\b)")

# 🔴 TIER 2 - ordinary English that a short provision can legitimately contain. `access denied` is
# the phrase a due-process argument is built out of, and this project's own negative control caught
# tier 1 firing on exactly that sentence: "the applicant was denied access to the record and now
# argues that access denied in these circumstances violates due process". Excluding that file drops
# a real provision from the corpus, so a correct quotation of it comes back NOT_FOUND - which is
# this tool's fabrication signal. A false positive here is more expensive than a miss, so these
# fire only when the phrase IS essentially the whole file, which is what an error page looks like
# and what a sentence of law never does.
_AMBIGUOUS_RE = re.compile(r"(?i)\b(?:access\s+denied|permission\s+denied|page\s+not\s+found"
                           r"|not\s+found|forbidden|unauthorized)\b")
_AMBIGUOUS_MAX = 60

# 🔴 The size above which a document is no longer plausibly an error page. The largest bot wall
# this project has measured was 900 characters of extracted text; 4 000 is deliberately generous.
# Above it a single tier-1 phrase is a PHRASE, not a verdict - see `looks_like_placeholder`.
_PLACEHOLDER_MAX = 4000


def looks_like_placeholder(text):
    """True when a file is a failed download rather than a provision.

    Exported because the fetch layer asks the same question about bytes that have just arrived: a
    server can return HTTP 200 with a body that says 404, and saving that into the library is how a
    topic gets counted as covered while the chapter is missing.

    🔴🔴 THE PREVIOUS VERSION OF THIS FUNCTION DELETED REAL LAW FROM THE CORPUS, AND THE FIX THAT
    CAUSED IT WAS THE FIX FOR THE OPPOSITE BUG. 0.7.1 moved the call out of the `< MIN_TEXT_LAYER`
    branch so a 900-character bot wall could be caught - correct, and it left tier 1 firing at every
    length. Measured 2026-08-05: 9 920 characters of 8 U.S.C. 1255 plus one scraped footer line
    reading "Please enable JavaScript to use this site" excluded the ENTIRE document, so every
    correct quotation of that statute would come back NOT_FOUND, which is this tool's accusation
    that the drafter invented it. A scraped `.gov` page keeping a noscript footer is the ordinary
    case, not a contrived one. Found by a reviewer that read the widened call site and asked what
    ELSE now reaches it - the question the fix's own author did not ask.

    So: a tier-1 string fires anywhere in a document small enough to BE an error page, and above
    that size it needs corroboration - two distinct tier-1 strings. A real interstitial says
    "just a moment" AND "checking your browser" AND "enable javascript"; a statute that happens to
    contain one such phrase says it once.
    """
    t = (text or "").strip()
    hits = {m.group(0).lower() for m in _PLACEHOLDER_RE.finditer(t)}
    if hits and (len(t) <= _PLACEHOLDER_MAX or len(hits) >= 2):
        return True
    return len(t) <= _AMBIGUOUS_MAX and bool(_AMBIGUOUS_RE.search(t))


# K194 (2026-12-10): the one folder walker lives in `walker` (it imports nothing but `os`), so the modules that read
# files no longer import the corpus for it; re-exported here (`__all__`) - hooks/session_anchor.py imports `walk` from
# `corpus`.
from .walker import walk, walk_error  # noqa: E402


def strip_refs(t, refs):
    """K099c: `(text, gone)` - `t` without the footnote references `refs` (`readers.footnote_refs`), each place spaced as
    a drafter types the sentence («statute.3 We», «statute. 3 We», «statute.3We» -> «statute. We»; «itself2,» ->
    «itself,»); `gone`, per reference: its `digits`, `kind`, where it stood in the new text (`at`) and in the new text's
    letters and digits (`aat`), how many letters and digits went (`n`) and the source's words before it (`before`)."""
    out, gone, last, pos, alen = [], [], 0, 0, 0
    for s, e, dg, kind in refs:
        if s < last:
            continue
        seg = t[last:s]
        prev, nxt = t[s - 1:s], t[e:e + 1]
        if prev == " " and nxt == " ":
            e += 1                                          # «statute. 3 We»: one space stays
        elif prev not in ("", " ") and nxt not in ("", " ") and (nxt.isalnum() or nxt in "([" + chr(0xA7) + "\"'"
                                                                 + chr(0x201C)):
            seg += " "                                      # «statute.3We»: the two words stay apart
        out.append(seg)
        pos += len(seg)
        alen += len(alnum(seg))
        gone.append({"digits": dg, "kind": kind, "at": pos, "aat": alen, "n": len(alnum(t[s:e])),
                     "before": " ".join(t[max(0, s - 60):s].split()[-3:])})
        last = e
    out.append(t[last:])
    return "".join(out), gone


class Corpus(object):
    """Three parallel indexes over the same documents, so a near-miss can be classified.

    * ``joined``  - normalised text. The exact index.
    * ``ajoined`` - letters and digits only. Answers *"same words, punctuation drifted"*.
    * ``hjoined`` - hyphens healed. Answers *"the SOURCE is line-broken, our quotation is fine"*.

    All three are one big string per index with a ``\\x00`` separator between documents, and file
    ownership is recovered by bisecting the offset table. ``\\x00`` is not alphanumeric and appears
    in no real document, so a match can never straddle two files - which would invent a sentence
    that exists in neither.
    """

    SEP = "\n\x00\n"

    def __init__(self, roots, exts=DEFAULT_EXT, derived_re=DERIVED_DEFAULT,
                 skip_dirs=(), cache_dir=None, quiet=False, sentinel=None,
                 superseded=(), files=None, keep=(), keep_root=None, own_titles=None, index=None):
        # K053: `index` - the library index (casefile.json «library_index», `corpus_for`): left out whatever it holds.
        # K046: `files` - index exactly these files instead of walking `roots` (`facts add` reads ONE exhibit with the
        # corpus's own reader, OCR-layer facts, picture pages and page index; a walk would read the whole folder).
        # K091: `keep` - casefile.json `keep_sources`: name / glob patterns (a file name, or a path from `keep_root`,
        # «/» between folders) of PRIMARY sources indexed although the name rule or the decision test would leave
        # them out. Never a sentinel stamp: this toolkit's own output is never a source.
        self.paths, self.starts = [], []    # K190b: astarts / ajoined, hstarts / hjoined are built on first use
        self.excluded_derived, self.excluded_stub, self.unreadable = [], [], []
        self.unreadable_msg = {}            # K089b: path in unreadable -> the reader's own message (why + what to do)
        self.cipher, self.cipher_why = [], {}   # K089b: INDEXED PDFs whose text is a kept cipher -> (why, do)
        self.derived_why = {}               # K091: path in excluded_derived -> why it was left out
        self.kept = []                      # K091: [(path, why a rule would have left it out)] kept by `keep`
        # K132: `own_titles(path, text)` -> [(address label, title)] - the packs' `self_title` (`corpus_for` passes
        # `PackSet.own_titles`); a file the name rule would leave out is indexed when every listed word of its name
        # stands in the official title its own page prints. `titled`: [(path, why)] - listed like `kept`.
        self.titled = []
        keep = [k.replace("\\", "/").lower() for k in (keep or ()) if isinstance(k, str) and k.strip()]
        self.excluded_empty, self.short_sources = [], []
        self.excluded_placeholder = []
        self.stub_why = {}                  # K093: path in excluded_stub -> why it has no usable text
        # K024: per indexed PDF, what drew its text (readers.text_layer) - an OCR layer is what an
        # OCR engine read, and every surface that shows a match there says so (ocr_layer below).
        self.layers = {}
        # K096: per indexed PDF, its picture pages (readers.picture_pages) - words in a picture or
        # drawn as shapes while the text layer holds little more than a label there. None: unmeasured.
        self.pictures = {}
        self.cache_dir = cache_dir          # K018: where the pages file of each PDF is kept
        # Paths the law register knows to have been replaced by a newer edition of the same
        # provision. They stay INDEXED on purpose - the words really are in a source on this
        # disk, and pretending otherwise would produce a NOT_FOUND, which in this tool's
        # vocabulary accuses the drafter of inventing it. What changes is the verdict.
        self.superseded = {os.path.normcase(os.path.abspath(p)) for p in (superseded or ())}
        drx = re.compile(derived_re, re.I) if derived_re else None
        # One string or several. Several, because a renamed tool must still recognise the stamp it
        # wrote under its old name - see the note beside SENTINELS in sentinel.py.
        sents = (sentinel,) if isinstance(sentinel, str) else tuple(sentinel or ())
        self.sentinels = sents              # K091b: the left-out view drops stamped files with the same test

        buf = []
        pos = 0
        def kept_by(p):
            if not keep:
                return False
            base = os.path.basename(p).lower()
            try:
                rel = os.path.relpath(p, keep_root).replace("\\", "/").lower() if keep_root else base
            except ValueError:                                  # another drive (E-1098): the name alone
                rel = base
            return any(fnmatch.fnmatchcase(base, k) or fnmatch.fnmatchcase(rel, k) for k in keep)

        index_key = os.path.normcase(os.path.abspath(index)) if index else None
        for p in (list(files) if files is not None else walk(roots, exts, skip_dirs)):
            if index_key and _same_file(p, index, index_key):
                self.excluded_derived.append(p)      # K053: the library's own index - before the name rule and `keep`
                self.derived_why[p] = LIBRARY_INDEX
                continue
            nm = drx.search(os.path.basename(p)) if drx else None
            t = None
            if nm:
                why = "its name: «%s»" % nm.group(0)
                if kept_by(p):
                    self.kept.append((p, why))
                else:
                    # 🔴 K132: unless the word is the document's own official title, printed by its own page.
                    t, own = _own_title(p, drx, own_titles, cache_dir)
                    if not own:
                        self.excluded_derived.append(p)
                        self.derived_why[p] = why
                        continue
                    self.titled.append((p, own))
            try:
                t = corpus_text(p, cache_dir) if t is None else t
            except Exception as exc:
                self.unreadable.append((p, type(exc).__name__))
                self.unreadable_msg[p] = str(exc)
                continue
            # 🔴 R77 (#336, agy37flash): 2000, not 400. The stamp is read from EXTRACTED text,
            # whose head an extractor is free to pad - a long source basename in a sidecar's
            # frontmatter alone eats 250 of the old 400. The write side cannot promise an offset
            # for every future artifact, so the read side carries the margin; suite_r77
            # enumerates every stamped writer in the package against this window.
            if any(s in t[:2000] for s in sents):
                self.excluded_derived.append(p)      # stamped as this toolkit's own output
                self.derived_why[p] = STAMPED
                continue
            if derived_re and is_index_copy(t):     # K053: a copy of the index, by its own heading and table
                self.excluded_derived.append(p)
                self.derived_why[p] = INDEX_COPY
                continue
            # K091: a file named as an I&N decision whose head prints none of a decision's caption lines (a model's
            # summary under the decision's name was the shelf's only copy of it) - out, loudly, unless kept.
            why = decision_claim_unmet(p, cache_dir) if derived_re else ""    # derived_re=None: no derived rules
            if why:
                if not kept_by(p):
                    self.excluded_derived.append(p)
                    self.derived_why[p] = why
                    continue
                self.kept.append((p, why))
            # 🔴 THE FLOOR APPLIES ONLY WHERE IT MEANS WHAT IT SAYS.
            #
            # `MIN_TEXT_LAYER` answers one question: *did the extraction fail?* That question
            # exists for a PDF or a DOCX, where 40 characters out of a 20-page document means the
            # text layer is a scan and needs OCR. It does not exist for a `.txt` or a `.md`: those
            # are exactly as long as they are, and plenty of real law is short - a definition, a
            # savings clause, a one-paragraph proclamation, a two-sentence policy update.
            #
            # Applied to every format alike, the floor threw a perfectly readable 71-character
            # provision out of the corpus and then advised the user to OCR it. A correct quotation
            # of that provision came back NOT FOUND, which in this tool's vocabulary is the
            # fabrication signal. **The check that exists to catch invented law was reporting real
            # law as invented**, with a diagnosis that could not be acted on.
            #
            # Found the way these things are found: a test fixture of mine fell under the floor
            # twice in two rounds. The first time I lengthened the fixture. The second time I asked
            # why the floor was there - and a trap that catches the author of the tests twice is a
            # defect in the tool, not in the tests.
            # 🔴 And the fix is NOT "drop the floor for text". Two useful signals were riding on
            # one test and the merge cost the more important one:
            #   * "your extraction failed, OCR it"      - must EXCLUDE: the text is not there.
            #   * "this looks like a downloaded placeholder rather than the real chapter"
            #                                            - must WARN AND INDEX: it may equally be
            #                                              a real short provision, and excluding it
            #                                              makes a correct quotation unverifiable.
            # Excluding on the second signal is how a true statement about a placeholder became a
            # false statement about a savings clause.
            if _extracted_format(p):
                # 🔴 R77 (#351, lunapro): for a PDF the question is asked of `no_text_layer`,
                # which tests the per-page RATE as well as the total. The bare floor here was
                # the one place the 41-page-scan lesson (see MIN_CHARS_PER_PAGE in readers)
                # had not reached: a long scan accumulates enough page furniture to pass any
                # document-wide floor, so the biggest scans were exactly the ones indexed as
                # thin garbage. The extraction is already cached, so the re-ask is cheap.
                # K093: and a SHORT PDF that reads as a typeset document on every count (see
                # readers.STAMP_BAND) is indexed with the short-source warning, like a short text
                # file - the reason is kept for the one that is not.
                if p.lower().endswith(".pdf"):
                    dead, why = pdf_text_verdict(p, cache_dir)
                    if dead:
                        self.excluded_stub.append(p)
                        self.stub_why[p] = why
                        continue
                    if len(t.strip()) < MIN_TEXT_LAYER:
                        self.short_sources.append(p)     # warned below, and indexed all the same
                elif len(t.strip()) < MIN_TEXT_LAYER:
                    self.excluded_stub.append(p)
                    continue
            elif not t.strip():
                # A plain-text source is indexed whatever its length; only a genuinely EMPTY one is
                # excluded, and it gets its own bucket so the advice printed is the true advice.
                self.excluded_empty.append(p)
                continue
            elif len(t.strip()) < MIN_TEXT_LAYER:
                self.short_sources.append(p)         # warned below, and indexed all the same
            # 🔴 THE PLACEHOLDER TEST RUNS ON EVERY TEXT SOURCE, NOT ONLY SHORT ONES.
            #
            # It used to sit inside the `< MIN_TEXT_LAYER` branch, so the tier-1 strings that
            # `looks_like_placeholder` documents as firing "wherever they appear" could not
            # fire anywhere except in a file under 200 characters. The comment and the call
            # site contradicted each other and the dangerous direction was the live one:
            # measured 2026-08-05, a 900-character bot wall was indexed as primary law and
            # "Checking your browser before accessing the site" came back VERIFIED. A modern
            # interstitial is tens of kilobytes; the length gate excluded exactly the ones
            # that matter. Found by an outside reviewer reading the call site rather than the
            # function - which is where the two disagreed.
            if looks_like_placeholder(t):
                self.excluded_placeholder.append(p)
                if p in self.short_sources:
                    self.short_sources.remove(p)
                continue
            if p.lower().endswith(".pdf"):
                try:
                    self.layers[p] = text_layer(p, cache_dir)
                except Exception:                                   # noqa: BLE001 - advisory
                    self.layers[p] = None
                try:
                    self.pictures[p] = picture_pages(p, cache_dir)
                except Exception:                                   # noqa: BLE001 - advisory
                    self.pictures[p] = None
            ck = cipher_kept(p)
            if ck:                                  # K089b: indexed, and named beside every verdict it can change
                self.cipher.append(p)
                self.cipher_why[p] = ck
            self.paths.append(p)
            self.starts.append(pos)
            buf.append(t)
            pos += len(t) + len(self.SEP)

        self.texts = buf
        self.joined = self.SEP.join(buf)
        self.ends = [s + len(t) for s, t in zip(self.starts, self.texts)]
        self._index_of = {p: i for i, p in enumerate(self.paths)}
        if not quiet:
            self.print_build()

    # -- K190b: the letters-and-digits and the hyphen-healed indexes, built on first use ----------------------------
    # Each was built with the corpus: `alnum` and `dehyph` of every indexed text (4.1 s of a warm 16.9 s build of the
    # 437-file shelf before `alnum` ran at C speed, K190), and a verbatim quotation needs neither. They are built from
    # `texts` the first time anything asks for them - the same function over the same texts in the same order, so the
    # same strings. Every view sets all four from its own texts or its base's (`current_view`, `only`, `footnote_view`).
    def __getattr__(self, name):
        if name in ("ajoined", "astarts"):
            self._build_index("a")
        elif name in ("hjoined", "hstarts"):
            self._build_index("h")
        else:
            raise AttributeError(name)
        return self.__dict__[name]

    def _build_index(self, kind):
        texts = self.__dict__.get("texts")
        if texts is None:
            raise AttributeError("%sjoined: the corpus has no texts yet" % kind)
        fold, sep = (alnum, "\x00") if kind == "a" else (dehyph, self.SEP)
        parts, starts, pos = [], [], 0
        for t in texts:
            f = fold(t)
            starts.append(pos)
            parts.append(f)
            pos += len(f) + len(sep)
        self.__dict__[kind + "starts"] = starts
        self.__dict__[kind + "joined"] = sep.join(parts)

    # -- reporting ------------------------------------------------------------------------------
    def print_build(self):
        print("corpus: %d files, %.1f MB of text" % (len(self.paths), len(self.joined) / 1e6))
        dwhy = getattr(self, "derived_why", {})
        # K053: the library index on its own lines - `keep_sources` is not its lever, so it is not in that list.
        for p in [p for p in self.excluded_derived if dwhy.get(p) in (LIBRARY_INDEX, INDEX_COPY)]:
            print("  LEFT OUT: %s" % p)
            print("         (%s)" % dwhy[p])
        rest = [p for p in self.excluded_derived if dwhy.get(p) not in (LIBRARY_INDEX, INDEX_COPY)]
        if rest:
            print("  EXCLUDED as derived (our own writing inside a sources directory) - %d:"
                  % len(rest))
            for p in rest:
                print("     %s" % p)
                if getattr(self, "derived_why", {}).get(p):
                    print("         (%s)" % self.derived_why[p])
            # K091: the lever is named where the list is read - the old line said «fix the pattern», and
            # no setting reached the pattern.
            print('     A primary source in this list? Name it in "keep_sources" in casefile.json (a file name, '
                  'or a glob such as "*Discretionary-Analysis*") - it is then indexed and listed as kept.')
        if getattr(self, "kept", None):
            print('  KEPT as primary sources by "keep_sources" although a rule would leave them out - %d:'
                  % len(self.kept))
            for p, why in self.kept:
                print("     %s" % p)
                print("         (%s)" % why)
        if getattr(self, "titled", None):
            # K132: loud on purpose - the one way our own writing could get past the name rule is listed here.
            print("  INDEXED although the name rule would leave them out - the word is the document's own official "
                  "title, printed by its own page - %d:" % len(self.titled))
            for p, why in self.titled:
                print("     %s" % p)
                print("         (%s)" % why)
            print("     Your own writing in this list? Give its name a word of your own («…-notes») or move it out "
                  "of the sources folder - it is then left out.")
        if self.excluded_stub:
            print("  NO TEXT LAYER (scan without OCR, or a stub) - %d:" % len(self.excluded_stub))
            for p in self.excluded_stub:
                print("     %s" % p)
                if getattr(self, "stub_why", {}).get(p):
                    print("         (%s)" % self.stub_why[p])
            # K098c: the language and the mode (readers.OCR_HOW) - most such files in a real matter carry a
            # typeset label that stops a plain OCRmyPDF run, over a picture that is often Russian.
            print("     A quotation from these produces a FALSE miss. %s." % OCR_HOW)
        if self.excluded_empty:
            # A separate bucket with separate advice. Telling someone to OCR a `.md` file is worse
            # than saying nothing: it is a diagnosis they cannot act on, for a cause that is not
            # theirs, and it sends them away from the real one.
            print("  EMPTY source file (no text at all) - %d:" % len(self.excluded_empty))
            for p in self.excluded_empty:
                print("     %s" % p)
            print("     These are empty, not unreadable - a failed download or a placeholder. "
                  "Re-fetch them; no OCR will help.")
        if self.excluded_placeholder:
            # Its own bucket and its own advice. This is neither "OCR it" nor "it is short": the
            # download did not bring back the document, and the fix is to fetch it again - very
            # often from a different URL, because a server that answers with a bot wall will keep
            # answering with one.
            print("  FAILED DOWNLOAD - the file says so itself (not the chapter) - %d:"
                  % len(self.excluded_placeholder))
            for p in self.excluded_placeholder:
                print("     %s" % p)
            print("     A server error page, a bot wall or a loading stub was saved instead of the "
                  "text. NOT indexed: a phrase from it would otherwise verify as law. Re-fetch it, "
                  "and open the file once to see what came back.")
        if self.short_sources:
            print("  SHORT text source (INDEXED, but check it) - %d:" % len(self.short_sources))
            for p in self.short_sources:
                print("     %s" % p)
            print("     Under %d characters. Either a real short provision - a definition, a "
                  "savings clause - or a placeholder you downloaded instead of the chapter. "
                  "It IS searchable either way; open it and decide." % MIN_TEXT_LAYER)
        nr = {d["path"]: d for d in self.not_read()}
        for p, err in self.unreadable:
            print("  !! unreadable: %s (%s)" % (p, err))
            if p in nr:                             # K089b: the reader's reason and its one command, never a bare name
                print("     %s %s" % (nr[p]["why"], nr[p]["do"]))
        n_ocr = len(self.ocr_files())
        if n_ocr:
            print("  OCR text layer - %d indexed file(s): a match there is what an OCR engine read "
                  "(`krokai library` lists them)" % n_ocr)
        pics = self.picture_files()
        if pics:
            print("  PICTURE PAGES - %d page(s) in %d indexed file(s): their words are in a picture or "
                  "drawn as shapes, not in the text - a quotation from them comes back NOT FOUND "
                  "(`krokai library` lists them)" % (sum(len(f["flagged"]) for _p, f in pics), len(pics)))
        unm = [p for p in self.paths if p.lower().endswith(".pdf") and getattr(self, "pictures", {}).get(p) is None]
        if unm:
            print("  picture pages NOT checked in %d PDF(s) - this needs PyMuPDF (pip install "
                  "\"krokai[all]\"), or the file could not be read" % len(unm))

    def ocr_layer(self, path):
        """K024: the layer facts when `path` is an indexed PDF whose text is wholly or partly an
        OCR layer; None for typeset text, a non-PDF, or a file whose layer could not be read."""
        lay = self.layers.get(path) if path else None
        return lay if lay and lay.get("class") in ("ocr", "mixed") else None

    def ocr_files(self):
        return [(p, self.layers[p]) for p in self.paths if self.ocr_layer(p)]

    def picture_pages(self, path):
        """K096: the picture-page facts of an indexed PDF that has at least one such page; None
        for any other file (see readers.picture_pages)."""
        f = getattr(self, "pictures", {}).get(path) if path else None
        return f if f and f.get("flagged") else None

    def picture_files(self):
        return [(p, self.pictures[p]) for p in self.paths if self.picture_pages(p)]

    def is_superseded(self, path):
        return bool(path) and os.path.normcase(os.path.abspath(path)) in self.superseded

    def current_view(self):
        """This corpus with every SUPERSEDED file blanked out - same offsets, so every lookup works.

        🔴 K028: a revision leaves most of a provision's text unchanged, so most quotations are in
        BOTH editions - and the lookups return the FIRST file, which is the old one whenever its
        name sorts first (`X.md` before `X__rev2.md`). A correct quotation of the law in force came
        back SUPERSEDED_EDITION, a dangerous verdict (probe `private` K028 `k028_probe_both.py`).
        `check()` re-asks the whole question here; built once, only when such a hit happens."""
        v = self.__dict__.get("_current_view")
        if v is not None:
            return v
        gone = [k for k, p in enumerate(self.paths) if self.is_superseded(p)]
        if not gone:
            self._current_view = self
            return self
        v = Corpus.__new__(Corpus)
        v.__dict__.update(self.__dict__)
        for memo in ("_copies", "_prints", "_alens", "_only", "_pages", "_footnote_view"):    # memos belong to their corpus
            v.__dict__.pop(memo, None)
        v.superseded = set()

        def blank(s, starts, sep):
            parts, last = [], 0
            for k in gone:
                lo = starts[k]
                hi = starts[k + 1] - sep if k + 1 < len(starts) else len(s)
                parts += [s[last:lo], "\x00" * (hi - lo)]
                last = hi
            parts.append(s[last:])
            return "".join(parts)

        v.joined = blank(self.joined, self.starts, len(self.SEP))
        v.ajoined = blank(self.ajoined, self.astarts, 1)
        v.hjoined = blank(self.hjoined, self.hstarts, len(self.SEP))
        v.astarts, v.hstarts = self.astarts, self.hstarts   # K190b: built lazily - maybe after the copy above
        g = set(gone)
        v.texts = ["\x00" * len(t) if k in g else t for k, t in enumerate(self.texts)]
        v._current_view = v
        self._current_view = v
        return v

    def not_read(self):
        """K089b: every source on disk whose text this install did not read - ``[{"path", "why", "do"}, ...]``: the
        files a reader could not open (no PDF engine, no `mammoth`, a .doc, a damaged file), then the indexed PDFs whose
        text is a broken font's cipher OCR could not repair here (`readers.cipher_kept`).

        🔴 Measured on main before K089b with the PDF engines and `mammoth` hidden, as a bare `pip install krokai` meets
        a matter: a TRUE sentence of an unread PDF or .docx came back NOT FOUND - «the shape a fabrication makes» - and
        the file was named only in the corpus lines above the verdict, with no reason and no command; in `check` an
        uncited one read «a corpus of statutes was never going to contain this». Every surface that gives a verdict the
        corpus could not decide names these files beside it. Never a verdict and never the exit code: what the corpus
        holds is graded as before. `why` is the reader's first line (the file name cut), `do` its last («Install one:
        <the command for this install>», «Convert it once: …»)."""
        out = []
        msgs = getattr(self, "unreadable_msg", {})
        for p, err in self.unreadable:
            lines = [ln.strip() for ln in (msgs.get(p) or "").splitlines() if ln.strip()]
            base = os.path.basename(p)
            why = lines[0] if lines else ""
            if why.startswith(base + " "):
                why = why[len(base) + 1:]
            elif why or not lines:
                why = "could not be read (%s%s)" % (err, ": " + why[:160] if why else "")
            out.append({"path": p, "why": why,
                        "do": lines[-1] if len(lines) > 1 else "Repair or re-download it, and run again."})
        for p in getattr(self, "cipher", ()):
            why, do = self.cipher_why[p]
            out.append({"path": p, "why": why, "do": do})
        return out

    def left_out_view(self, skip=()):
        """K091b: the files this corpus LEFT OUT as our own writing - by the name rule or the decision test - indexed on
        their own, so a quotation the corpus does not grade clean can be asked «are these words in one of THEM?». Built
        on first use and kept (a run whose quotations are all clean never reads those files); None when there is none.

        🔴 Measured on a copy of a real matter's law shelf (2026-12-04): both copies of a Policy Manual chapter
        («Chapter 6 - Adjudicative Review») were left out by the name rule; a verbatim sentence of it came back
        NOT_FOUND - with «the source IS on this disk», the fabrication shape - and a sentence of an older copy of
        another chapter came back OPERATOR against the indexed copy. Neither row said the words stand on disk.
        Three things never enter this view, each a way to name the wrong file:
          * this toolkit's own output - it quotes the drafts it checked, so every flagged quotation would be «found»
            in last run's REPORT.md (the name rule catches «REPORT» before the stamp test, so the stamp is asked
            again here, of the text); the library index and its copies too (K053) - a list of what is downloaded,
            whose words prove nothing about the law and which `keep_sources` never brings back;
          * the drafts themselves (`skip`: the draft folders) - a draft named «…-draft.md» inside a sources folder
            is left out by its name and holds every quotation it makes;
          * a file left out as a stub, a placeholder, empty or unreadable - there is no text to ask.
        The view never changes a verdict: a left-out file is not a source until the user keeps it (`keep_sources`).
        """
        memo = self.__dict__.setdefault("_left_out", {})
        key = tuple(sorted({os.path.normcase(os.path.abspath(s)) for s in skip or () if s}))
        if key in memo:
            return memo[key]

        def under(p):
            q = os.path.normcase(os.path.abspath(p))
            return any(q == k or q.startswith(k.rstrip("\\/") + os.sep) for k in key)
        why = getattr(self, "derived_why", {})
        files = [p for p in self.excluded_derived if why.get(p) not in NEVER_A_SOURCE and not under(p)]   # K053: + index
        memo[key] = Corpus([], files=files, derived_re=None, cache_dir=self.cache_dir, quiet=True,
                           sentinel=getattr(self, "sentinels", ())) if files else None
        return memo[key]

    # -- K025: copies of one document ------------------------------------------------------------
    def copies_of(self, path):
        """K025: ``[(other_path, share), ...]`` - the other indexed files that hold the SAME document
        as `path` (see COPY_SHARE), best first, where `path` or the other file is an OCR text layer.
        A superseded edition is never a copy (K028 owns editions). Computed per file on first ask."""
        k = self._index_of.get(path) if path else None
        if k is None or self.is_superseded(path):
            return []
        memo = self.__dict__.setdefault("_copies", {})
        if path in memo:
            return memo[path]
        alens = self.__dict__.get("_alens")
        if alens is None:
            ends = self.astarts[1:] + [len(self.ajoined) + 1]
            alens = self._alens = [e - 1 - s for s, e in zip(self.astarts, ends)]
        prints = self.__dict__.setdefault("_prints", {})

        def fp(j):
            p = self.paths[j]
            if p not in prints:
                prints[p] = copy_print(self.texts[j])
            return prints[p]

        mine_ocr, out = bool(self.ocr_layer(path)), []
        for j, other in enumerate(self.paths):
            if j == k or self.is_superseded(other) or not (mine_ocr or self.ocr_layer(other)):
                continue
            lo, hi = sorted((alens[k], alens[j]))
            if not hi or lo < COPY_LEN * hi:
                continue
            a, b = fp(k), fp(j)
            if min(len(a), len(b)) < _COPY_MIN:
                continue
            share = len(a & b) / float(max(len(a), len(b)))
            if share >= COPY_SHARE:
                out.append((other, round(share, 2)))
        out.sort(key=lambda x: (-x[1], x[0]))
        memo[path] = out
        return out

    def only(self, paths):
        """K025: this corpus cut down to `paths` (re-indexed) - «what does THIS copy say». Every
        lookup and every verdict question runs on it unchanged. Cached per set of paths."""
        key = tuple(p for p in paths if p in self._index_of)
        memo = self.__dict__.setdefault("_only", {})
        if key in memo:
            return memo[key]
        v = Corpus.__new__(Corpus)
        v.__dict__.update(self.__dict__)
        for name in ("_current_view", "_copies", "_prints", "_alens", "_only", "_pages", "_footnote_view"):
            v.__dict__.pop(name, None)
        v.superseded = set()
        v.paths = list(key)
        v.texts = [self.texts[self._index_of[p]] for p in key]
        v.starts, v.astarts, v.hstarts, abuf, hbuf = [], [], [], [], []
        pos = apos = hpos = 0
        for t in v.texts:
            at, ht = alnum(t), dehyph(t)
            v.starts.append(pos)
            v.astarts.append(apos)
            v.hstarts.append(hpos)
            abuf.append(at)
            hbuf.append(ht)
            pos += len(t) + len(self.SEP)
            apos += len(at) + 1
            hpos += len(ht) + len(self.SEP)
        v.joined = self.SEP.join(v.texts)
        v.ajoined = "\x00".join(abuf)
        v.hjoined = self.SEP.join(hbuf)
        v.ends = [s + len(t) for s, t in zip(v.starts, v.texts)]
        v._index_of = {p: i for i, p in enumerate(v.paths)}
        memo[key] = v
        return v

    # -- K099c: the footnote references a page proves ---------------------------------------------
    def footnote_view(self):
        """K099c: the files whose pages PROVE footnote references (`readers.footnote_refs` - the PDF's typography, the
        page's markup, GPO's «\\N\\»), indexed again with those references taken out (`strip_refs`); None when no file
        proves one. Built on first need and kept, like `left_out_view`: `verify.check` asks it a second reading of a
        quotation the corpus does not grade clean, and `verify._occurrences` maps a match in it back to the file's own
        offsets (`footnote_source`) so the page and the zone are named as for a verbatim quotation. A view holds no
        footnote view of its own."""
        if "_footnote_view" in self.__dict__:
            return self.__dict__["_footnote_view"]
        refs = self.__dict__.setdefault("_fn_refs", {})     # path -> its references: the same text in every view
        keep, texts, gone = [], [], {}
        for k, p in enumerate(self.paths):
            t = self.texts[k]
            if not t or t[0] == "\x00":
                continue                                    # blanked by `current_view`
            if p not in refs:
                try:
                    refs[p] = footnote_refs(p, t, self.__dict__.get("cache_dir"))
                except Exception:                           # noqa: BLE001 - advisory: nothing proven, nothing forgiven
                    refs[p] = []
            if refs[p]:
                t2, g = strip_refs(t, refs[p])
                keep.append(p)
                texts.append(t2)
                gone[p] = g
        v = None
        if keep:
            v = Corpus.__new__(Corpus)
            v.__dict__.update(self.__dict__)
            for name in ("_current_view", "_copies", "_prints", "_alens", "_only", "_pages", "_zones", "_marks",
                         "_left_out"):
                v.__dict__.pop(name, None)
            v.paths, v.texts = keep, texts
            v.starts, v.astarts, v.hstarts, abuf, hbuf = [], [], [], [], []
            pos = apos = hpos = 0
            for t in texts:
                at, ht = alnum(t), dehyph(t)
                v.starts.append(pos)
                v.astarts.append(apos)
                v.hstarts.append(hpos)
                abuf.append(at)
                hbuf.append(ht)
                pos += len(t) + len(self.SEP)
                apos += len(at) + 1
                hpos += len(ht) + len(self.SEP)
            v.joined = self.SEP.join(texts)
            v.ajoined = "\x00".join(abuf)
            v.hjoined = self.SEP.join(hbuf)
            v.ends = [s + len(t) for s, t in zip(v.starts, texts)]
            v._index_of = {p: i for i, p in enumerate(keep)}
            v.footnotes = gone
            v.__dict__["_footnote_view"] = None
        self.__dict__["_footnote_view"] = v
        return v

    def footnote_source(self, path, aoff):
        """K099c, on a footnote view: the file's OWN letters-and-digits offset for `aoff`, an offset in this view's text
        of `path` - the reference digits taken out before it are counted back in."""
        return aoff + sum(g["n"] for g in getattr(self, "footnotes", {}).get(path, ()) if g["aat"] <= aoff)

    # -- K018: the page of a match ----------------------------------------------------------------
    def aspan(self, path):
        """`(lo, hi)` - where `path`'s letters-and-digits text stands in `ajoined`; None if absent."""
        k = self._index_of.get(path) if path else None
        if k is None:
            return None
        lo = self.astarts[k]
        return lo, (self.astarts[k + 1] - 1 if k + 1 < len(self.astarts) else len(self.ajoined))

    def page_ends(self, path):
        """K018: `(ends, why)` for an indexed PDF - `ends[i]` is the letters-and-digits offset (in
        that file) where its page i+1 ends, checked against THIS corpus's text of the file
        (`readers.page_table`); `(None, why)` when its pages cannot be told; `(None, "")` for a
        file that has no pages (not an indexed PDF). Asked per file on first need, never at build:
        most files never hold a match."""
        span = self.aspan(path)
        if span is None or not path.lower().endswith(".pdf"):
            return None, ""
        memo = self.__dict__.setdefault("_pages", {})
        if path not in memo:
            try:
                memo[path] = page_table_facts(path, self.ajoined[span[0]:span[1]],
                                              self.__dict__.get("cache_dir"))
            except Exception as exc:                              # noqa: BLE001 - advisory
                memo[path] = (None, "%s while its pages were measured" % type(exc).__name__, {})
        return memo[path][:2]

    def printed_run(self, path):
        """K018b: the printed-page run of an indexed PDF whose pages add up (`readers._printed_pages`
        - offset, per-page kinds, why), None when its pages cannot be told."""
        if self.page_ends(path)[0] is None:
            return None
        return (self.__dict__["_pages"][path][2] or {}).get("printed")

    def marker_ends(self, path):
        """K018b: `(ends, labels, why)` for an indexed text source with GPO page markers
        (`readers.marker_table`); `(None, None, "")` for one without, or for a PDF."""
        span = self.aspan(path)
        if span is None or path.lower().endswith(".pdf"):
            return None, None, ""
        memo = self.__dict__.setdefault("_marks", {})
        if path not in memo:
            try:
                memo[path] = marker_table(path, self.ajoined[span[0]:span[1]])
            except Exception as exc:                              # noqa: BLE001 - advisory
                memo[path] = (None, None, "%s while its page markers were read" % type(exc).__name__)
        return memo[path]

    # -- K018c: the zone of a decision a match stands in -------------------------------------------
    def zones(self, path):
        """K018c: `(zones, why)` for an indexed decision (`readers.zone_table` - `[(start, kind, line)]`
        in its letters-and-digits text), `(None, why)` when its zones cannot be told, `(None, "")` for a
        file that is not a decision. Asked per file on first need, like the pages."""
        span = self.aspan(path)
        if span is None:
            return None, ""
        memo = self.__dict__.setdefault("_zones", {})
        if path not in memo:
            try:
                memo[path] = zone_table(path, self.ajoined[span[0]:span[1]], self.__dict__.get("cache_dir"))
            except Exception as exc:                              # noqa: BLE001 - advisory
                memo[path] = (None, "%s while its zones were read" % type(exc).__name__)
        return memo[path]

    def zone_at(self, path, offset):
        """K018c: `(kind, line)` of the zone holding the `joined` offset `offset` of `path`; None when
        the file has no zones (`wrong_speaker` asks it for every occurrence)."""
        zs = self.zones(path)[0]
        if not zs:
            return None
        k = self._index_of[path]
        a = len(alnum(self.texts[k][:max(0, offset - self.starts[k])]))
        z = zs[bisect.bisect_right([s for s, _k, _l in zs], a) - 1]
        return z[1], z[2]

    # -- lookup ---------------------------------------------------------------------------------
    def _owner(self, i):
        return self.paths[bisect.bisect_right(self.starts, i) - 1]

    def find(self, needle):
        i = self.joined.find(needle)
        return None if i < 0 else self._owner(i)

    def find_pos(self, needle):
        i = self.joined.find(needle)
        return (None, -1) if i < 0 else (self._owner(i), i)

    def find_all_pos(self, needle, cap=40):
        """EVERY occurrence, not just the first.

        A single sentence can sit in three different Federal Register preambles. Asking *"what
        follows this quotation"* only at the first hit answers the question about the wrong copy.
        """
        out, i = [], self.joined.find(needle)
        while i >= 0 and len(out) < cap:
            out.append((self._owner(i), i))
            i = self.joined.find(needle, i + 1)
        return out

    def find_alnum(self, needle):
        i = self.ajoined.find(needle)
        return None if i < 0 else self.paths[bisect.bisect_right(self.astarts, i) - 1]

    def find_hyph(self, needle):
        i = self.hjoined.find(needle)
        return None if i < 0 else self.paths[bisect.bisect_right(self.hstarts, i) - 1]

    def all_in_order(self, parts, restrict_to=None):
        """Is there ONE file holding every fragment, in order, without overlap?

        Three defects lived in the obvious version of this function:

        1. 🔴 **One document, not "the corpus".** Searching each fragment across the whole corpus and
           calling it a match welds two unrelated authorities into a sentence that exists in neither.

        2. 🔴 **The first occurrence is the wrong occurrence.** ``str.find`` returns the earliest
           hit anywhere, and one provision is quoted in several preambles, so the earliest hits of
           different fragments legitimately land in different files. Measured cost of getting this
           wrong: **26 false accusations against 4 real ones.** The correct test is *"is there at
           least one document where all fragments appear in order"*.

        3. 🔴 **Non-overlapping.** Advancing the cursor by one character let fragment N+1 start
           *inside* fragment N and still count as "after" it. Measured impact on the corpus at the
           time: zero cases - which is exactly why it had to be fixed then, rather than after it
           mattered.

        Returns `(path, [offsets])`, choosing the placement with the smallest total gap so that
        "what the ellipsis hides" describes the passage actually meant.

        ``restrict_to``: only these paths - the address layer re-asks this question inside the files
        at the CITED address (K012), because an elided quotation is never contained whole.
        """
        best = (None, None, None)
        if not parts:
            return None, None
        for path, txt in zip(self.paths, self.texts):
            if restrict_to is not None and path not in restrict_to:
                continue
            start = -1
            for _ in range(200):
                s0 = txt.find(parts[0], start + 1)
                if s0 < 0:
                    break
                start = s0
                cur, offs, ok = s0 + len(parts[0]) - 1, [s0], True
                for p in parts[1:]:
                    i = txt.find(p, cur + 1)
                    if i < 0:
                        ok = False
                        break
                    offs.append(i)
                    cur = i + len(p) - 1
                if not ok:
                    continue
                gap = sum(offs[k + 1] - (offs[k] + len(parts[k])) for k in range(len(parts) - 1))
                if best[0] is None or gap < best[2]:
                    best = (path, offs, gap)
            if best[0] is not None and best[2] == 0:
                break                                  # contiguous: cannot do better
        return best[0], best[1]

    # -- context --------------------------------------------------------------------------------
    def window(self, path, offset, span, before=120, after=220):
        """🔴 Both ends are clamped to the FILE. An earlier version clamped only the low end, so a
        window near the end of a document ran past the separator and quoted the *next* document as
        though it belonged to this one. Confirmed by execution, not by reading."""
        k = self._index_of[path]
        lo = max(self.starts[k], offset - before)
        hi = min(self.ends[k], offset + span + after)
        return self.joined[lo:hi]

    def after(self, path, offset, span, n=260):
        k = self._index_of[path]
        lo = offset + span
        return self.joined[lo: min(self.ends[k], lo + n)]

    def before(self, path, offset, n=220):
        k = self._index_of[path]
        return self.joined[max(self.starts[k], offset - n): offset]

    def text_of(self, path):
        return self.texts[self._index_of[path]]

    def gaps(self, path, parts, offs):
        """What the ellipses actually hide, in the source's own words."""
        txt = self.text_of(path)
        out = []
        for k in range(len(parts) - 1):
            a = offs[k] + len(parts[k])
            b = offs[k + 1]
            if b > a:
                out.append(" ".join(txt[a:b].split()))
        return out


# K194b (2026-12-10): THE constructor of a matter's corpus lives beside the corpus - moved verbatim from `run`, which
# imports it back. In `run` (a command) it made every lower module that needed a corpus (`bank add`, `library
# --category`) import the command, and through it the world outside (`fetch`, for the superseded set): the shape
# that let a fix in one command silently change another (E-1279). The three names it reads are imported where it
# runs, as `fetch`'s was: the packs (`citations`), the superseded set (`register`) and the stamp (`sentinel`).
def corpus_for(cfg, quiet=True):
    """THE one way to build a matter's corpus, with both protections armed.

    🔴 R76 (kimik3, grokbuild, lunapro converged - rated CRITICAL by two of them): sentinel
    exclusion and superseded-edition tracking are constructor PARAMETERS, and only
    `scan_matter` remembered to pass them. `krokai quote` - the documented door for «check
    this before you paste it» - plus `mutate --report` and `review --audit` all built a bare
    Corpus: sidecars inside `law/` were indexed as primary sources and SUPERSEDED_EDITION was
    unreachable, so the same text got different verdicts depending on which command asked.
    The law register comment survives here: without `superseded=`, both editions are indexed
    and a quotation of superseded law comes back VERIFIED - measured 2026-08-05, and it
    silently voided the NOT_FOUND doctrine for every revised provision.
    """
    from .citations import load_packs           # K194b: named where it runs, the same object `run` held
    from .register import superseded_paths      # K194b: the register's reader, no longer `fetch`
    from .sentinel import SENTINELS
    return Corpus(cfg.source_dirs, skip_dirs=set(cfg["skip_dirs"]),
                  cache_dir=cfg.cache, quiet=quiet, sentinel=SENTINELS,
                  superseded=superseded_paths(cfg.root, cfg.abs(cfg["library_index"])),   # K113
                  keep=cfg.get("keep_sources") or (), keep_root=cfg.root,    # K091: the user's lever
                  own_titles=load_packs(cfg["citation_packs"]).own_titles,   # K132: a name that IS its own title
                  index=cfg.abs(cfg["library_index"]))                       # K053: the library index is no source
