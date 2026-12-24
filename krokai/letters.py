# -*- coding: utf-8 -*-
"""K268b: support letters that share long runs of the same words - an advisory beside `check`'s verdicts, never a
verdict, never the exit code, never the law corpus, and never a claim about who wrote a letter.

🔴 K268 (2026-12-10): krokai read every exhibit and compared none with another, while an officer who meets the same
words in letters signed by different people may ask who wrote them. On one real matter's letters (private record K268
part 1) every pair of translated letters shared the translator's certificate, the same letters stood under two ids in
one package, and one pair of letters by different signers shared a 22-word claim inside a reworded sentence. A naive
comparison flags every translated letter; a «drop whatever repeats» rule hides the worst case - letters written from
one template. So the blocks that legitimately repeat are named, set aside and COUNTED, and nothing else is excused.

What is compared (designed and measured before it was built, private record K268 part 1):
- a LETTER is an exhibit whose caption in a tier A / B draft's own exhibit list names one (`caption_is_letter`: a
  letter of recommendation, reference or support, a testimonial, an expert opinion; «Letter from ...», «... Assessment
  from ...» or «Letter: ...» unless the caption says invitation, appreciation, request, intent, confirmation ... -
  measured on six real papers' captions, where it named exactly the letters graded by hand), with every file named
  with its id (`exhibit_quote.exhibit_files`). The corpus decides which file has text (a scan, a picture, a broken
  font is NAMED, never skipped silently); `read_any` gives the file's lines;
- set aside first, and counted: the filer's exhibit stamp and page-number lines; a translator's certificate (a
  sentence carrying two of certify / translation / fluent / accurate / competent, one of them translation, with the
  sentences beside it that carry one); contact and letterhead lines (an e-mail, a web address, a phone number, a line
  that opens with an «address:» label, a street or a postal number on a short line); a closing sentence of at most 40
  words that offers
  to be contacted beside a «questions / information / please» word (K268c: on the real copy two letters by different
  signers shared only such a sentence, and a letterhead's long «address:» line named another pair by itself);
- words are matched on their letters and digits alone, so a word a PDF split in two («doc ument») still matches; every
  file of one letter is compared with every file of the other, whatever its script, and the line says in which files
  (a translation and its original are compared on their own sides - a translator alone can make or hide a shared run);
- two files that hold at least half of the smaller one's words in order are named as THE SAME TEXT under two ids (one
  line per pair of letters, never a named pair as well) - a letter filed in two packages, or one letter signed by two
  people: read both signatures;
- otherwise a pair of letters is NAMED when one shared run is 16 words or longer, or when shared runs of 8+ words cover
  20 % of the smaller file; a pair whose longest run is 12-15 words is counted, never named. A run the petition quotes
  is not excused: two letters that share it still share it.
- 🔴 K380c2 (design K380b D10, 2026-12-22): with the support-letters register (`krokai letters`), the compared set is the
  captioned letters ∪ the exhibits a person registered − the exhibits a person excluded. On the K380 probe matter a
  «Declaration» carried the 40-word template paragraph two captioned letters shared, and no caption rule could reach it
  without naming every declaration a letter. The CALLER passes the two id lists (`scan(..., registered=, excluded=)`):
  this module never reads the register - its relations, its provenance - so shared wording can never become a claim
  about who drafted a letter. The summary's «register» names each difference from the captions both ways; no register
  = the caption set, byte for byte.
Measured on that matter (one grader, 18 letters, 153 pairs): one pair named, two more at 13 words, generic letter
phrases under 16 words, no template (runs cover at most ~5 % of the smaller letter). One matter cannot set a precision:
a named pair is a reason to read both letters, nothing more. It cannot see: a letter that is a scan or a picture (named,
not read); paraphrase, and shared STRUCTURE told in new words; who copied whom; several letters filed under one id (read
as one letter); a letter in no exhibit list, or whose caption calls it otherwise (a declaration, an affidavit, a
statement, a caption in another language), unless a person registered it; an id two packages use for different
documents (read as one exhibit)."""
from __future__ import annotations

import bisect
import os
import re

TIERS = ("A", "B")
SEED = 6            # words: the exact window a run grows from (WCopyfind's recommended shortest phrase)
COUNT_MIN = 8       # words: a run counts toward coverage and order from this length (part 1's counting unit)
RUN_NOTE = 12       # words: a longest run of RUN_NOTE..RUN_FIRE-1 is counted, never named
RUN_FIRE = 16       # words: one shared run this long names the pair
COVER_FIRE = 0.20   # share of the smaller file covered by runs of COUNT_MIN+ words that names the pair
SAME_SHARE = 0.50   # share of the smaller file's words two files hold in order: the same text under two ids
LINE_MAX = 160      # characters: a stamp or contact line longer than this is a paragraph and is kept
SEED_MAX = 400      # a window standing more often than this is page furniture, never a seed
CUT = 200           # characters of a shared run's words printed
CAP = 80
_JOIN = ""          # words joined into the letters-and-digits stream - nothing between them: a split word heals

# ------------------------------------------------------------------------------------------------ the letter unit
_STRONG = re.compile(
    r"\b(?:letters?\s+of\s+(?:recommendation|reference|support|endorsement)|recommendation|testimonials?|"
    r"(?:expert|advisory)\s+opinions?|opinion\s+letters?|(?:reference|support|supporting|endorsement|recommendation)"
    r"\s+letters?|letters?\s+in\s+support\s+of)\b", re.I)
# «Letter: <a name>» / «Assessment: <a name>» - a name after the colon (two capitalised words, a title allowed): on the
# real lists «Letter: <a programme>» and «Assessment: +58 ...» named a training letter and a report
_NAME = r"\s*:\s*(?:(?:Dr|Prof|Mr|Ms|Mrs)\.?\s+)?[A-Z][\w.'’-]*,?\s+[A-Z]"
_WEAK = re.compile(r"\b(?i:letters?\s+from|assessment\s+(?:from|by))\b|\b(?i:letter|assessment)" + _NAME)
_VETO = re.compile(r"\b(?:invit\w*|appreciat\w*|gratitude|thank\w*|request\w*|intent|confirm\w*|accept\w*|offer\w*|"
                   r"admission|approv\w*|determination|cover|denial|notice|receipt|reply|response|engagement|"
                   r"termination|resignation|verif\w*)\b", re.I)


def caption_is_letter(caption, eid=""):
    """True when an exhibit-list caption names a letter of recommendation, reference or support, a testimonial or an
    expert opinion. A strong word decides alone; «Letter from», «Letter:», «Assessment from / by», «Assessment:» count
    unless the caption names another kind of letter (an invitation, an appreciation, a request, a letter of intent, a
    confirmation, an acceptance, an offer ...). Measured: on six real papers' lists «support» alone named «support
    centers» and «supporting documents», «reference» a certificate - neither is a word here."""
    c = (caption or "").replace(eid, " ") if eid else (caption or "")
    if _STRONG.search(c):
        return True
    return bool(_WEAK.search(c)) and not _VETO.search(c)


def letters_named(docs, cfg):
    """{id: [draft files]} - every exhibit whose caption in a tier A / B draft's own exhibit list names a letter (the
    rows `exhibit_stages.list_rows` reads: a .docx draft's tables kept)."""
    from .exhibit_stages import _series, list_rows
    series = _series(cfg)
    out = {}
    for tier, rel, body, _mt in docs:
        if tier not in TIERS:
            continue
        for eid, rows in list_rows(cfg, rel, body, series).items():
            if any(caption_is_letter(r, eid) for r in rows):
                f = rel.replace(os.sep, "/")
                if f not in out.setdefault(eid, []):
                    out[eid].append(f)
    return out


def _idkey(e):
    m = re.match(r"([A-Za-z]*)-?(\d+)(.*)$", e or "")      # K347: a numbered id «12» has no letter
    return (m.group(1).upper(), int(m.group(2)), m.group(3)) if m else ((e or "").upper(), 0, "")


# ------------------------------------------------------------------------------------- the blocks set aside
_STAMP = re.compile(r"^[\W_]*(?:exhibits?|exh\.?|ex\.)\s*(?:[A-Za-z]{1,3}\s?-?\s?)?\d+", re.I)   # K347: «Exhibit 12» too
_PAGE = re.compile(r"^[\W_]*(?:page|стр\.?|страница)?\s*\d{1,4}(?:\s*(?:of|из|/)\s*\d{1,4})?[\W_]*$", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_WEB = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|gov|edu|io|info|ru|by|ua|kz|uk|de|"
                  r"it|fr|es|ca|us)\b", re.I)
_PHONE = re.compile(r"\+?[\d(][\d\s().-]{8,}\d")
_PHONE_WORD = re.compile(r"\b(?:tel|phone|fax|mobile|cell|тел|факс|моб)\b\.?\s*:?\s*\+?\(?\d", re.I)
_STREET = re.compile(r"\b(?:street|st\.|avenue|ave\.?|road|rd\.|boulevard|blvd\.?|lane|drive|suite|"
                     r"ул\.|улица|проспект|пр-т|переулок|пер\.)", re.I)
_POSTAL = re.compile(r"\b\d{5,6}\b")
# K268c: a line labelled as an address is a letterhead line however many words it holds - on the real copy a letterhead's
# «... address: <country>, <district>, <street>, <house>, <room>» line ran past eight words and named a pair by itself.
# The label OPENS the line (at most three words before it): the same copy printed the verb - «... does not explicitly
# address: it ...» - inside a paragraph line
_ADDR = re.compile(r"^[\W_]*(?:[^\W\d_]+[\s/,.-]+){0,3}(?:address|адрес)\s*:", re.I)
_CERT = re.compile(r"\b(certif|translat|fluen|accura|competen|proficien)\w*", re.I)
# K268c: a closing courtesy sentence - an offer to be contacted beside a «questions / information / please» word. On the
# real copy two letters by different signers shared one such sentence, 19 words, as the only run between them: generic
# letter wording, set aside and counted like the certificate, never excused silently
_CLOSE = re.compile(r"\b(?:contact|reach)\s+(?:me|us)\b|\b(?:обра[щт]|связ)\w*\s+(?:ко?\s+мне|к\s+нам|со\s+мной|"
                    r"с\s+нами)\b", re.I)
_CLOSE_ASK = re.compile(r"\b(?:questions?|information|clarifications?|details|hesitate|feel\s+free|please|вопрос\w*|"
                        r"информац\w*|уточнен\w*|пожалуйста|стесняйтесь)\b", re.I)
CLOSE_MAX = 40      # words: a longer «sentence» is text a lost full stop glued together - kept, never set aside
_SENT = re.compile(r"(?<=[.!?])\s+")
_TOK = re.compile(r"[^\W_]+")
_LAT = re.compile(r"[A-Za-zÀ-ɏ]")
_CYR = re.compile(r"[Ѐ-ԯ]")


def _contact(s):
    """A contact or letterhead line: an e-mail, a web address, a phone number (9+ digits, or a «tel» word before
    digits), a line that opens with an «address:» label, or - on a line of at most eight words - a street word beside a
    digit or a postal number."""
    if _EMAIL.search(s) or _WEB.search(s) or _PHONE_WORD.search(s) or _ADDR.search(s):
        return True
    if any(sum(ch.isdigit() for ch in m.group(0)) >= 9 for m in _PHONE.finditer(s)):
        return True
    if len(s.split()) <= 8 and ((_STREET.search(s) and re.search(r"\d", s)) or _POSTAL.search(s)):
        return True
    return False


def _cert_marks(s):
    return {m.group(1).lower() for m in _CERT.finditer(s)}


def _script(text):
    lat, cyr = len(_LAT.findall(text)), len(_CYR.findall(text))
    if not lat and not cyr:
        return "other"
    return "Cyrillic" if cyr > lat else "Latin"


def body(raw):
    """One file's words once the four blocks are set aside (stamp / page-number lines, contact lines, a translator's
    certificate, closing «contact me» sentences): {low, orig, starts, ends, stream, script, set_aside}.
    `low` the casefolded words, `orig` as written, `stream` the letters and digits of `low` joined by `_JOIN` (nothing:
    a word a PDF split in two reads as one), `starts` / `ends` each word's place in the stream."""
    from .normalize import normalise
    kept, stamp, contact = [], 0, 0
    for line in (raw or "").splitlines():
        s = line.strip()
        if s and len(s) <= LINE_MAX and (_STAMP.match(s) or _PAGE.match(s)):
            stamp += 1
            continue
        if s and len(s) <= LINE_MAX and _contact(s):
            contact += 1
            continue
        kept.append(line)
    sents = [x for x in _SENT.split(normalise("\n".join(kept))) if x.strip()]
    marks = [_cert_marks(x) for x in sents]
    drop = set()
    for i, m in enumerate(marks):
        if len(m) >= 2 and "translat" in m:
            drop.add(i)
            for step in (-1, 1):
                k = i + step
                while 0 <= k < len(sents) and marks[k] and k not in drop:
                    drop.add(k)
                    k += step
    close = {i for i, x in enumerate(sents) if i not in drop and _CLOSE.search(x) and _CLOSE_ASK.search(x)
             and len(_TOK.findall(x)) <= CLOSE_MAX}
    low, orig, starts, ends, pos = [], [], [], [], 0
    for i, x in enumerate(sents):
        if i in drop or i in close:
            continue
        for m in _TOK.finditer(x):
            w = m.group(0)
            lw = "".join(ch for ch in w.casefold() if ch.isalnum())
            if not lw:
                continue
            orig.append(w)
            low.append(lw)
            starts.append(pos)
            pos += len(lw)
            ends.append(pos)
            pos += len(_JOIN)
    text = " ".join(x for i, x in enumerate(sents) if i not in drop and i not in close)
    return {"low": low, "orig": orig, "starts": starts, "ends": ends, "stream": _JOIN.join(low),
            "script": _script(text),
            "set_aside": {"stamp": stamp, "contact": contact, "certificate": len(drop), "closing": len(close)}}


# ------------------------------------------------------------------------------------------------ the runs
def _fwd(A, i, B, j):
    """How many characters A[i:] and B[j:] share from their start."""
    n, step, lim = 0, 256, min(len(A) - i, len(B) - j)
    while step:
        if n + step <= lim and A[i + n:i + n + step] == B[j + n:j + n + step]:
            n += step
        else:
            step //= 2
    return n


def _bwd(A, i, B, j):
    """How many characters A[:i] and B[:j] share at their end."""
    n, step, lim = 0, 256, min(i, j)
    while step:
        if n + step <= lim and A[i - n - step:i - n] == B[j - n - step:j - n]:
            n += step
        else:
            step //= 2
    return n


def _words(f, s, e):
    """(first, last) index of the words lying wholly inside stream span [s, e) of file `f`."""
    return bisect.bisect_left(f["starts"], s), bisect.bisect_right(f["ends"], e) - 1


def runs(files):
    """{(i, j): [(sa, ea, sb, eb)]} for files i < j of DIFFERENT letters: every maximal shared stretch of their
    letters-and-digits streams grown from a shared window of SEED words."""
    index = {}
    for fi, f in enumerate(files):
        low = f["low"]
        for k in range(len(low) - SEED + 1):
            index.setdefault(tuple(low[k:k + SEED]), []).append((fi, k))
    found = {}
    for hits in index.values():
        if len(hits) < 2 or len(hits) > SEED_MAX:
            continue
        for x, (fi, ki) in enumerate(hits):
            for fj, kj in hits[x + 1:]:
                if files[fi]["id"] == files[fj]["id"]:
                    continue                    # the files of one letter are versions, never a pair
                (i, ka), (j, kb) = sorted(((fi, ki), (fj, kj)))
                A, B = files[i], files[j]
                pa, pb = A["starts"][ka], B["starts"][kb]
                got = found.setdefault((i, j), [])
                if any(sa - sb == pa - pb and sa <= pa < ea for sa, ea, sb, _eb in got):
                    continue                    # inside a stretch already grown on this diagonal
                lb, rf = _bwd(A["stream"], pa, B["stream"], pb), _fwd(A["stream"], pa, B["stream"], pb)
                got.append((pa - lb, pa + rf, pb - lb, pb + rf))
    return found


def pair_stats(A, B, stretches):
    """The shared runs of two files in words: {longest, run, cover, order} - `longest` counted on the side with fewer
    words (a split word counts once), `cover` the share of the smaller file under runs of COUNT_MIN+ words, `order` the
    share of the smaller file's words the two hold in the same order."""
    items = []
    for sa, ea, sb, eb in stretches:
        ka, ma = _words(A, sa, ea)
        kb, mb = _words(B, sb, eb)
        if ma >= ka and mb >= kb:
            items.append((min(ma - ka, mb - kb) + 1, ka, ma, kb, mb))
    small_a = len(A["low"]) <= len(B["low"])
    small = A if small_a else B
    if not items:
        return {"longest": 0, "run": "", "cover": 0.0, "order": 0.0}
    w, ka, ma, kb, mb = max(items)
    run = " ".join(A["orig"][ka:ma + 1] if (ma - ka) <= (mb - kb) else B["orig"][kb:mb + 1])
    big = sorted((it for it in items if it[0] >= COUNT_MIN), key=lambda t: (t[1], t[3]))
    cov = set()
    for _w, ka, ma, kb, mb in big:
        cov.update(range(ka, ma + 1) if small_a else range(kb, mb + 1))
    best = []
    for x, (_w, ka, ma, kb, mb) in enumerate(big):
        own = (ma - ka + 1) if small_a else (mb - kb + 1)
        prev = [best[y] for y, it in enumerate(big[:x]) if it[2] < ka and it[4] < kb]
        best.append(own + max(prev or [0]))
    n = max(1, len(small["low"]))
    return {"longest": w, "run": run if len(run) <= CUT else run[:CUT - 1] + "…", "cover": round(len(cov) / n, 3),
            "order": round(max(best or [0]) / n, 3)}


def text_pairs(items, cache_dir=None):
    """K439g2 (K439f D6 b): the same detector over any exhibits' texts - `items` [(exhibit id, path)], each file read
    whole (`readers.read_any`) and through `body`. Returns {"pairs": [{a, b, longest, run, cover, order}], "read": the
    files compared, "not_read": [(id, why)], "fire": RUN_FIRE, "same": SAME_SHARE}: one line per pair of ids, named on
    the letters' own rule (a run of RUN_FIRE+ words, COVER_FIRE of the smaller text under runs of COUNT_MIN+, or
    SAME_SHARE of its words in order). Measured on sample 08 (K439g2): an outlet's story and another outlet's reprint of
    it - a 20-word shared run - read with no line in `petition status`; the letters' scan reads only letter exhibits."""
    from .readers import read_any
    files, not_read = [], []
    for eid, p in items:
        try:
            f = body(read_any(p, cache_dir))
        except Exception as exc:                        # noqa: BLE001 - a reader's failure is a fact about the file
            not_read.append((eid, "the reader failed (%s)" % type(exc).__name__))
            continue
        if not f["low"]:
            not_read.append((eid, "no words krokai read"))
            continue
        f.update(id=eid, path=p)
        files.append(f)
    best = {}
    for (i, j), stretches in runs(files).items():
        st = pair_stats(files[i], files[j], stretches)
        if st["order"] >= SAME_SHARE or st["longest"] >= RUN_FIRE or st["cover"] >= COVER_FIRE:
            a, b = sorted((files[i]["id"], files[j]["id"]), key=_idkey)
            if (a, b) not in best or (st["order"], st["longest"]) > (best[(a, b)]["order"], best[(a, b)]["longest"]):
                best[(a, b)] = dict(st, a=a, b=b)
    return {"pairs": [best[k] for k in sorted(best, key=lambda k: (_idkey(k[0]), _idkey(k[1])))], "read": len(files),
            "not_read": not_read, "fire": RUN_FIRE, "same": SAME_SHARE}


# ------------------------------------------------------------------------------------------------ the check
def _why_not(p, corp, indexed, nread, other):
    """Why a letter's file gave no words - "" when it did. `other`: `exhibit_quote.text_split`'s - K280's one rule."""
    if p in other:
        return other[p][1]
    if corp is None:
        return "not read"
    if p in nread:
        return nread[p] or "not read"
    if p in indexed:
        return "" if (corp.text_of(p) or "").strip() else "no text"
    if p in getattr(corp, "stub_why", {}):
        return "a scan - no text layer krokai can use (%s)" % corp.stub_why[p]
    un = dict(getattr(corp, "unreadable", ()) or ())
    if p in un:
        return (str(un[p]).splitlines() or ["not read"])[0]
    if p in getattr(corp, "excluded_stub", ()):
        return "a scan or too little text - under the corpus's text floor"
    if p in getattr(corp, "excluded_empty", ()):
        return "an empty file"
    if p in getattr(corp, "excluded_placeholder", ()):
        return "a placeholder page, not the document"
    return "not indexed"


def scan(docs, cfg, printer=print, quiet=False, registered=None, excluded=None):
    """Compare the words of every letter the drafts' exhibit lists name - with a register (K380c2), also every exhibit
    a person registered, less every exhibit a person excluded (`registered` / `excluded`: the caller's id lists; both
    None = no register, the caption set). Returns the summary result.json carries as «letters_shared»: the letters,
    what was set aside, the pairs named, the same text under two ids, the 12-15 count, the letters and files not read;
    with a register also «register»: the ids compared only because a person registered them, the captioned ids nobody
    registered, the captioned ids a person excluded (left out)."""
    from .exhibit_stages import _rel
    named = letters_named(docs, cfg)
    reg = None
    if registered is None and excluded is None:
        ids = sorted(named, key=_idkey)
    else:
        regd, excl = set(registered or ()), set(excluded or ())
        reg = {"registered": sorted(regd - excl, key=_idkey), "excluded": sorted(excl, key=_idkey),
               "register_only": sorted(regd - excl - set(named), key=_idkey),
               "caption_only": sorted(set(named) - regd - excl, key=_idkey),
               "excluded_named": sorted(excl & set(named), key=_idkey)}
        ids = sorted((set(named) | regd) - excl, key=_idkey)
    folders = list(cfg["exhibits"] or ())
    on_disk = [d for d in folders if os.path.isdir(cfg.abs(d))]
    out = {"folders": folders, "folders_on_disk": on_disk, "letters": ids, "named_in": named, "compared": [],
           "not_read": [], "files_read": 0, "set_aside": {"certificate": 0, "stamp": 0, "contact": 0, "closing": 0},
           "letter_pairs": 0, "pairs": [], "same_text": [], "near": 0}
    if reg is not None:
        out["register"] = reg
    if not ids or not on_disk:
        return out
    from .corpus import Corpus
    from .exhibit_quote import exhibit_files, text_split
    from .readers import read_any
    files_of = exhibit_files(cfg, ids)
    paths, other = text_split(sorted({p for e in ids for p in files_of.get(e, ())}))
    corp = None
    if paths:
        if not quiet:
            printer("letters: reading %d file(s) of the %d letter exhibit(s) the drafts' lists name%s"
                    % (len(paths), len(ids), " or a person registered" if reg is not None else ""))
        corp = Corpus([], files=paths, derived_re=None, cache_dir=cfg.cache, quiet=True)
    indexed = set(corp.paths) if corp is not None else set()
    nread = {d["path"]: d.get("why", "") for d in (corp.not_read() if corp is not None and hasattr(corp, "not_read")
                                                   else ())}
    files = []
    for e in ids:
        ps = files_of.get(e) or []
        unread, got, cert = [], 0, False
        for p in ps:
            why = _why_not(p, corp, indexed, nread, other)
            f = None
            if not why:
                try:
                    f = body(read_any(p, cfg.cache))
                except Exception as exc:                # noqa: BLE001 - a reader's failure is a fact about the file
                    why = "the reader failed (%s)" % type(exc).__name__
            if f is not None and not f["low"]:
                why = "no words left once its stamp, contact and certificate lines were set aside"
            if f is not None:
                for k in ("stamp", "contact", "closing"):
                    out["set_aside"][k] += f["set_aside"][k]
                cert = cert or bool(f["set_aside"]["certificate"])
            if why:
                unread.append({"file": _rel(p, cfg.root), "why": why})
                continue
            f.update(id=e, path=p, file=_rel(p, cfg.root))
            files.append(f)
            got += 1
        out["set_aside"]["certificate"] += cert
        if got:
            out["compared"].append(e)
        if not ps:
            out["not_read"].append({"id": e, "files": 0, "read": 0, "unread": [], "why": "no file named with the id"})
        elif unread:
            out["not_read"].append({"id": e, "files": len(ps), "read": got, "unread": unread,
                                    "why": "no file krokai read" if not got else "some files not read"})
    out["files_read"] = len(files)
    n = len(out["compared"])
    out["letter_pairs"] = n * (n - 1) // 2
    sides, same = {}, {}
    for (i, j), stretches in runs(files).items():
        A, B = files[i], files[j]
        st = pair_stats(A, B, stretches)
        a, b = sorted((A["id"], B["id"]), key=_idkey)
        if st["order"] >= SAME_SHARE:
            # K268c: one line per PAIR OF LETTERS - a letter filed twice with its translation is two file pairs
            if (a, b) not in same or st["order"] > same[(a, b)]["share"]:
                same[(a, b)] = {"a": a, "b": b, "share": st["order"], "files": [A["file"], B["file"]]}
            continue
        script = A["script"] if A["script"] == B["script"] else " / ".join(sorted((A["script"], B["script"])))
        side = sides.setdefault((a, b), {}).get(script)
        if side is None or (st["longest"], st["cover"]) > (side["longest"], side["cover"]):
            sides[(a, b)][script] = dict(st, script=script, files=[A["file"], B["file"]])
    for (a, b), by in sorted(sides.items(), key=lambda kv: (_idkey(kv[0][0]), _idkey(kv[0][1]))):
        if (a, b) in same:
            continue                    # the same text under two ids is its own line, never a named pair as well
        ss = sorted(by.values(), key=lambda s: (-s["longest"], -s["cover"], s["script"]))
        top = max(s["longest"] for s in ss)
        cover = max(s["cover"] for s in ss)
        if top >= RUN_FIRE or cover >= COVER_FIRE:
            out["pairs"].append({"a": a, "b": b, "longest": top, "cover": cover,
                                 "sides": [{k: s[k] for k in ("script", "files", "longest", "cover", "run")}
                                           for s in ss if s["longest"] >= COUNT_MIN or s["cover"] >= COVER_FIRE]})
        elif top >= RUN_NOTE:
            out["near"] += 1
    out["same_text"] = sorted(same.values(), key=lambda s: (_idkey(s["a"]), _idkey(s["b"])))
    return out


# ------------------------------------------------------------------------------------------------ the text
def _not_read_counts(summary):
    nr = summary.get("not_read") or []
    whole = sum(1 for r in nr if not r.get("read"))
    part = sum(len(r.get("unread") or ()) for r in nr if r.get("read"))
    return whole, part


def console_lines(summary, cap=CAP):
    """One advisory line for the console summary (none when no draft's exhibit list names a letter). 🟡 when a pair
    is named, a text stands under two ids, or a letter was not read."""
    if not summary or not summary.get("letters"):
        return []
    n = len(summary["letters"])
    reg = summary.get("register")                       # K380c2: only with a register - else the caption line, as it was
    if not summary.get("folders_on_disk"):
        return ["🟡 LETTERS THAT SHARE WORDING, tiers A+B: %d exhibit(s) the drafts' own exhibit lists describe as "
                "letters (of recommendation or support, expert opinions ...)%s, but no exhibit folder is on disk "
                "(casefile.json «exhibits»: %s) - name it there and `check` compares the letters' words."
                % (n, " or a person registered (krokai letters)" if reg is not None else "",
                   ", ".join(str(d) for d in summary.get("folders") or []) or "-")]
    pairs, same = summary.get("pairs") or [], summary.get("same_text") or []
    whole, part = _not_read_counts(summary)
    sa = summary.get("set_aside") or {}
    names = ("REPORT.md names each" if len(pairs) <= cap and len(same) <= cap
             else "REPORT.md names the first %d of each list (result.json: all)" % cap)
    via = ""
    if reg is not None:
        k = len(reg.get("excluded_named") or ())
        via = " or registered in krokai letters%s" % (" (%d captioned letter(s) a person excluded left out)" % k
                                                      if k else "")
    return ["%sLETTERS THAT SHARE WORDING, tiers A+B: %d letter exhibit(s) named in the drafts' exhibit lists%s, %d "
            "compared - %d pair(s) share a run of %d+ words or runs covering %d %%+ of the smaller letter · %d pair(s) "
            "hold the same text under two ids · %d pair(s) share a longest run of %d-%d words (counted, not named) · set "
            "aside first: a translator's certificate in %d letter(s), %d stamp / page-number line(s), %d contact "
            "line(s), %d closing «contact me» sentence(s)%s. Advisory, never the exit code; a shared run is a reason to "
            "read both letters, not proof of who wrote them; %s."
            % ("🟡 " if pairs or same or whole or part else "", n, via, len(summary.get("compared") or []), len(pairs),
               RUN_FIRE, int(COVER_FIRE * 100), len(same), summary.get("near", 0), RUN_NOTE, RUN_FIRE - 1,
               sa.get("certificate", 0), sa.get("stamp", 0), sa.get("contact", 0), sa.get("closing", 0),
               " · not read: %d letter(s) with no file krokai read, %d file(s) beside a read one" % (whole, part)
               if whole or part else "", names)]


def _side_name(script):
    """«their Latin-script files» / «a Cyrillic-script and a Latin-script file»."""
    parts = [s.strip() for s in script.split("/")]
    if len(parts) == 1:
        return "their %s-script files" % parts[0]
    return "a %s-script and a %s-script file" % (parts[0], parts[1])


def pair_text(p):
    """One named pair, in one line, and the words of its longest run."""
    sides = "; ".join("%s (`%s`, `%s`): longest run %d words, runs of %d+ words cover %d %% of the smaller"
                      % (_side_name(s["script"]), s["files"][0], s["files"][1], s["longest"], COUNT_MIN,
                         round(100 * s["cover"]))
                      for s in p["sides"])
    run = next((s["run"] for s in p["sides"] if s["longest"] == p["longest"]), "")
    return ["* 🟡 %s and %s share wording - %s. Read both letters: the same words from two signers may be a source both "
            "quote, or one drafter." % (p["a"], p["b"], sides), "  > %s" % run.replace("\n", " ")]


def report_md(summary, cap=CAP):
    """REPORT.md section: what is compared and set aside, the counts, each named pair with its run, each text under
    two ids, the letters not read, what it cannot see."""
    if not summary or not summary.get("letters"):
        return []
    md = ["## Letters that share wording", "",
          "Each exhibit whose caption in a tier A / B draft's own exhibit list names a letter (of recommendation, "
          "reference or support, a testimonial, an expert opinion; «Letter from ...» unless the caption names an "
          "invitation, a request, an appreciation, a letter of intent, a confirmation ...) is read from the files "
          "named with its id (casefile.json «exhibits»), and its words are compared with every other letter's. First "
          "set aside, and counted: the filer's exhibit stamp and page-number lines, a translator's certificate, "
          "contact and letterhead lines, a closing sentence that offers to answer questions («please contact me») - "
          "these repeat by design. A pair is named when one run of the same words is "
          "%d words or longer, or runs of %d+ words cover %d %% of the smaller file; a longest run of %d-%d words is "
          "counted only. Words are matched on their letters and digits, so a word a PDF split in two still matches. "
          "Two files holding half of the smaller one's words in order are the same text under two ids. Advisory: it "
          "never changes a verdict or the exit code, and it never says who wrote a letter - a shared run may be a "
          "quotation both letters take from one source, the petitioner's own words, or one drafter. Read both "
          "letters." % (RUN_FIRE, COUNT_MIN, int(COVER_FIRE * 100), RUN_NOTE, RUN_FIRE - 1), ""]
    reg = summary.get("register")                       # K380c2: only with a register - else the caption text, as it was
    if reg is not None:
        md += ["With the support-letters register (`krokai letters`): an exhibit a person registered is compared too, "
               "whatever its caption calls it (a declaration, an affidavit), and an exhibit a person excluded is left "
               "out, whatever its caption says - `krokai letters` prints who stated each, and why.", ""]
    if not summary.get("folders_on_disk"):
        return md + ["🟡 %d exhibit(s) are described as letters%s, but no exhibit folder is on disk (casefile.json "
                     "«exhibits»: %s) - nothing was compared."
                     % (len(summary["letters"]), " or registered" if reg is not None else "",
                        ", ".join(str(d) for d in summary.get("folders") or []) or "-"), ""]
    pairs, same = summary.get("pairs") or [], summary.get("same_text") or []
    sa = summary.get("set_aside") or {}
    md += ["Letters named%s: %d (%s); compared %d, %d file(s) read, %d letter pair(s) - named %d · the same text under "
           "two ids %d · a longest run of %d-%d words %d. Set aside: a translator's certificate in %d letter(s), %d "
           "stamp / page-number line(s), %d contact line(s), %d closing «contact me» sentence(s)."
           % (" or registered" if reg is not None else "", len(summary["letters"]),
              ", ".join(summary["letters"][:cap]), len(summary.get("compared") or []),
              summary.get("files_read", 0), summary.get("letter_pairs", 0), len(pairs), len(same), RUN_NOTE,
              RUN_FIRE - 1, summary.get("near", 0), sa.get("certificate", 0), sa.get("stamp", 0),
              sa.get("contact", 0), sa.get("closing", 0)), ""]
    if reg is not None:
        both = []
        for k, what in (("register_only", "registered, no exhibit list captions them as letters - compared because a "
                                          "person registered them"),
                        ("caption_only", "captioned as letters, nobody registered them - compared by their caption "
                                         "(`krokai letters add <id>` records what each states)"),
                        ("excluded_named", "🟡 excluded by a person while a caption still names them - left out; read "
                                           "both (`krokai letters` prints why)")):
            if reg.get(k):
                both.append("* %s: %s%s" % (what, ", ".join(reg[k][:cap]),
                                            " and %d more" % (len(reg[k]) - cap) if len(reg[k]) > cap else ""))
        if both:
            md += ["The captions and the register, both ways:"] + both + [""]
    for p in pairs[:cap]:
        md += pair_text(p)
    if len(pairs) > cap:
        md += ["* … and %d more (result.json: «letters_shared»)" % (len(pairs) - cap)]
    if same:
        md += ["", "The same text under two ids - a letter filed twice, or one letter signed by two people (read both "
               "signatures):"]
        md += ["* %s and %s: %d %% of the smaller file's words in the same order (`%s`, `%s`)"
               % (s["a"], s["b"], round(100 * s["share"]), s["files"][0], s["files"][1]) for s in same[:cap]]
        if len(same) > cap:
            md += ["* … and %d more" % (len(same) - cap)]
    nr = summary.get("not_read") or []
    if nr:
        md += ["", "Not read - their words were compared with nothing:"]
        for r in nr[:cap]:
            if not r.get("files"):
                md += ["* %s: %s" % (r["id"], r.get("why", ""))]
            else:
                md += ["* %s: %d of %d file(s) not read - %s" % (r["id"], len(r.get("unread") or ()), r["files"],
                                                                 "; ".join("`%s`: %s" % (u["file"], u["why"])
                                                                           for u in (r.get("unread") or ())[:4]))]
        if len(nr) > cap:
            md += ["* … and %d more" % (len(nr) - cap)]
    md += ["", "It cannot see: a letter that is a scan or a picture (named above); paraphrase, and shared structure "
           "told in new words; who copied whom; several letters filed under one id (read as one); a letter in no "
           "exhibit list, or whose caption calls it a declaration, an affidavit or a statement, or is in another "
           "language%s; an id two packages use for different documents (read as one exhibit)."
           % (" - unless a person registered it (a registered declaration is compared)" if reg is not None else ""), ""]
    return md
