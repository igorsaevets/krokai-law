# -*- coding: utf-8 -*-
"""Address binding: "found in the corpus" is not the same claim as "found where you said".

WHAT THIS ANSWERS
-----------------
``verify.check()`` answers *"are these words in some primary source?"*. That is a real question and
it catches fabrication. It is also, on its own, the reason a checker can bless a citation that
sends the reader to the wrong page - and an opposing reader who follows a pincite and finds nothing
has been handed a free argument about your care.

So this layer answers the second question: *"were the words found in the document whose address is
printed next to them?"*

FOUR OUTCOMES, AND "COULD NOT TELL" IS ONE OF THEM
--------------------------------------------------
``MATCHED`` · ``MISMATCH`` · ``NO_NEARBY_CITATION`` · ``ADDRESS_NOT_IN_CORPUS``

The last two exist so that *"I could not check"* never quietly renders as *"it checked out"*. That
distinction is the whole ethic of this toolkit: for a document that gets filed,
``NO_NEARBY_CITATION`` means **do not award a green** - not because something is wrong, but because
nothing can be verified about an address that was never written down.

ANCHOR-MISS REPAIR, AND WHY IT HAS NO FLOOR OF ITS OWN (K340)
-------------------------------------------------------------
When the global search landed in file X but the cited address points at file Y, one possibility is
that the quotation is fine and the *global anchor* simply found another copy first - the same
provision is reprinted in several places. So the text is re-tested inside file Y, and if it is
there, the verdict is repaired to VERIFIED with an explicit note that the previous verdict was an
anchor miss.

🔴 K340: the repair used to start at 60 characters, contributed by one reviewer («a short stock phrase can occur
by coincidence inside the file at the cited address»), while `check` takes quotations from 45 (`min_quote_length`).
So a 45-59 character quotation was never looked for at its own address, and FOUND_ELSEWHERE - «NOT in the document
cited beside it», the detail «the string is NOT there» - stated an absence no search had made. Measured on a real
petition (private record K340): short Policy Manual phrases, each verbatim in the cited chapter, read red with that
sentence, beside short quotations the cited file truly lacks. A stock phrase is not a matter of length: longer
quotations the repair finds at the cited address stand in many files of the corpus too, and the global search
already calls a 45-character quotation VERIFIED wherever it stands. The repair asks the narrower question - the
cited files only, the same tiers - of every quotation `check` takes, and FOUND_ELSEWHERE comes only after it.

A FILE THAT ONLY CITES THE RULE IS NOT ITS HOME (K228b)
-------------------------------------------------------
The pack binds a regulation's part (a statute's section) to any file that cites its sections often
enough - so a policy chapter that reprints the rule stays an acceptable home («deliberately lazy»,
`citations.py`). But a decision, a Federal Register preamble or a manual chapter writes words the rule
never prints, and a quotation of THOSE words under the rule's citation read MATCHED: measured on main
(private record K228), a sentence that stands only in Matter of Dhanasar, cited «8 CFR 204.5(k)(2)»,
read NOT_FOUND with the regulation alone on disk and PUNCTUATION + MATCHED once the decision sat beside
it; 40 of 40 such quotations on a shelf of 437 law files read clean + MATCHED, and nothing else named
them. So for a CFR / U.S.C. key the files that ARE the rule (`KeyMap.strict`: a filename rule, or the
rule's own section heading near the top) are its homes whenever one is on disk; a file bound only by
the body rule is a home only when none is (`KeyMap.homes` - the lazy fallback). A quotation found in
such a file is MATCHED when the rule's own file holds it too (`check` asked there), or when a citation
in the wide ring names the file it stands in - a filed petition's quotation of a Federal Register
preamble stands under that document's heading while its ±140 ring holds the NEXT heading's CFR
citation; else it is a MISMATCH that names the file as one that only cites the rule.

K305: a Federal Register citation the same way - its homes are the documents whose own pages hold
the cited page (`citations.fr_pages`: GPO's «[Pages a-b]» header, a PDF page's running head), and a
later rule or an eCFR source note that prints «91 FR 22952» is one only when no such document is on
disk.
"""
from __future__ import annotations

import os
import sys                                # R77 minor: address rule failures print to stderr.

from .citations import fr_own
from .corpus import NEVER_A_SOURCE
from .normalize import normalise, alnum, dehyph, ellipsis_parts, prepare_quote
from .subsections import sections_in
from .verdicts import CLEAN
from .verify import check, cut_by_places, elision_verdict, leading_cut, truncated_condition

__all__ = ["KeyMap", "address_check", "repair_anchor_miss", "fold", "ADDRESS_CLEAN", "own_heading"]

# K228b: the address kinds whose files are told apart into the rule itself and a document that only cites it, and the
# window where a file that IS the rule prints its own section heading - the same 8 000 characters `file_matches`
# reads as a file's head. Measured on the K101b shelf (private record K228 §2): host-named uscode.house.gov copies
# print it at 1 207-1 338 characters, an agency page reprinting the regulation at 5 956; the 45 Federal Register
# rules that print an amended section's heading do so in the regulatory text at 13 037 or later - a rule amended
# since is quoted from there in its OLD words, so a heading anywhere in the file would keep those words MATCHED.
# K305: a Federal Register citation too - its own document is the file whose GPO header or running heads print the
# cited page (`citations.fr_pages`); a later document, a decision or an eCFR source note that PRINTS «91 FR 22952» is a
# home only when no such document is on disk. Measured on an agent's matter (private record K305): rows read «not on
# disk» while the cited rule was, a quotation of the April rule read FOUND_ELSEWHERE through a May rule that cites it,
# a MISMATCH listed citing files beside the proposed rule on disk, and a MATCHED rested on a citing file of another
# citation in the wide ring.
STRICT_KINDS = ("cfr", "usc", "fr")
OWN_HEAD = 8000


def _key_order(k):
    return tuple(str(x) for x in k)


def own_heading(key, text):
    """K228b: does `text` print the OWN heading of a section of the part `key` names (of the section, for a U.S.C.
    key) within its first `OWN_HEAD` characters? `subsections.sections_in` reads the heading - a «§ 204.5 Title.»
    followed by «(a)» or a capital, never one cited in prose («under § 204.5 ...»)."""
    part = str(key[2]).lower()
    for sid, (start, _end) in sections_in((text or "")[:OWN_HEAD + 1000], key[0]).items():
        mine = sid.split(".")[0] if key[0] == "cfr" else sid
        if start < OWN_HEAD and mine.lower() == part:
            return True
    return False

# Verdicts for which a mismatched address is worth upgrading into its own finding. If the text
# already failed on its own, the address note is appended rather than promoted - two complaints
# about one quotation read as two defects.
#
# 🔴 R76: DERIVED from `verdicts.CLEAN`, no longer a third hand-typed list. The old tuple had
# drifted in both directions (spark12cont): it held SCATTERED - so the FOUND_ELSEWHERE promotion
# below would say «found verbatim» about a quotation that is verbatim NOWHERE as one passage -
# and it lacked WRONG_SPEAKER, so a verbatim quotation with a wrong attribution AND a wrong
# address kept its advisory verdict instead of the loud FOUND_ELSEWHERE.
ADDRESS_CLEAN = tuple(CLEAN)


class KeyMap(object):
    """address key -> the corpus files that could plausibly hold it.

    Resolution is computed once per key and cached: there are a few dozen distinct addresses and the
    corpus is megabytes, so re-walking it for each of several thousand quotations would cost more
    than the whole check.
    """

    def __init__(self, corpus, packs):
        self.corpus = corpus
        self.packs = packs
        self._cache = {}
        self._strict = {}
        self._texts = None

    def strict(self, key):
        """K228b: the files of `resolve(key)` that ARE the rule - for a CFR / U.S.C. key a filename rule holds
        (`file_matches` with no body) or the file prints the rule's own section heading in its head (`own_heading`).
        K305: for a Federal Register key a filename rule, or the file prints the cited page as its own (`fr_own`).
        Other kinds: `resolve(key)` unchanged."""
        if key[0] not in STRICT_KINDS:
            return self.resolve(key)
        if key not in self._strict:
            if self._texts is None:
                self._texts = dict(zip(self.corpus.paths, self.corpus.texts))
            out = []
            for p in self.resolve(key):
                try:
                    named = self.packs.file_matches(key, p, "")
                except Exception:                    # noqa: BLE001 - `resolve` already named a broken rule
                    named = False
                text = self._texts.get(p, "")
                if named or (fr_own(key[1:], text) if key[0] == "fr" else own_heading(key, text)):
                    out.append(p)
            self._strict[key] = out
        return self._strict[key]

    def homes(self, key):
        """K228b: the files a citation of `key` sends the reader to - the rule's own files when one is on disk, else
        every file `resolve` binds (a reprint of a rule that is not downloaded stays its home: `citations.py`)."""
        return self.strict(key) or self.resolve(key)

    def resolve(self, key):
        if key not in self._cache:
            hits, fails = [], 0
            for path, text in zip(self.corpus.paths, self.corpus.texts):
                try:
                    if self.packs.file_matches(key, path, text):
                        hits.append(path)
                except Exception as exc:
                    # 🔴 R77 (#356 / F15, qwen38max + orglm53): a bare `continue` here made a
                    # broken pack rule indistinguishable from a non-matching file - the file
                    # silently left the resolution, the address then read ADDRESS_NOT_IN_CORPUS,
                    # and the advice said "download it" about a source already on disk. Loud,
                    # bounded, never fatal: one broken rule must not kill the whole check.
                    fails += 1
                    if fails <= 3:
                        # 🔴 R77 (spark12cont MINOR): these prints used to pollute stdout, which
                        # `krokai check`'s report parsers scanned line-by-line. Moved to stderr
                        # so the exception message is still LOUD (never swallowed - the whole
                        # point of #356) without contaminating the parsed report. Selftest
                        # (`suite_r77` #356) captures stderr for its pin.
                        print("  !! address rule failed on %s for %s: %s"
                              % (os.path.basename(path), "/".join(str(x) for x in key),
                                 type(exc).__name__), file=sys.stderr)
                    continue
            if fails > 3:
                print("  !! ...and %d more rule failures for %s"
                      % (fails - 3, "/".join(str(x) for x in key)), file=sys.stderr)
            self._cache[key] = hits
        return self._cache[key]


REFETCH = ("Re-fetch or repair that file - downloading it again from the same URL will likely fail the "
           "same way.")


def _excluded_match(keys, corpus, packs):
    """Files the corpus EXCLUDED whose filename matches one of the cited keys, with the reason and what to do.

    Filename rules only (`body=""`): the excluded file's content is exactly what could not be
    trusted, so it does not get a vote. Returns `[(path, why, advice), ...]`, worst reason first.

    🔴 K091b (2026-12-04): two of the corpus's exclusion lists were missing here, so a cited file
    left out by its NAME (since K091 «Chapter 6 - Adjudicative Review» is, for «Review») or one its
    reader could not open (a .docx on an install without mammoth - E-1160) read «not in your sources
    folder. Download it» - while it sat on disk, and the download would come back as the same file.
    Each pool now carries its own advice: re-fetching cures a bot wall, never a name rule.
    """
    why = getattr(corpus, "derived_why", {})
    pools = (("a failed download - the file itself says it is an error page or a bot wall", REFETCH,
              [(p, "") for p in getattr(corpus, "excluded_placeholder", ())]),
             ("a scan with no usable text layer (or a stub)", REFETCH,
              [(p, "") for p in getattr(corpus, "excluded_stub", ())]),
             ("an empty file", REFETCH, [(p, "") for p in getattr(corpus, "excluded_empty", ())]),
             # K089b: the reader's own action - the one command for THIS install (`engines.command_for`), never a
             # hard-coded `pip install "krokai[all]"` that a clone, a pipx or a uv install cannot run as typed.
             ("a file its reader could not open (%s)", None,
              [(p, err) for p, err in getattr(corpus, "unreadable", ())]),
             ("our own writing (%s)",
              "If it IS the official text, add it to `keep_sources` in casefile.json and run again; if it is "
              "notes or a summary about it, download the official text.",
              [(p, why.get(p, "")) for p in getattr(corpus, "excluded_derived", ())
               if why.get(p) not in NEVER_A_SOURCE]))         # K053: the library index is never «our writing to keep»
    out = []
    for what, advice, items in pools:
        for p, arg in items:
            for k in keys:
                try:
                    if packs.file_matches(k, p, ""):
                        out.append((p, what % arg if "%s" in what else what, advice or _read_advice(p, corpus)))
                        break
                except Exception:
                    continue
    return out


def _read_advice(path, corpus):
    """K089b: what makes an unread file readable - the reader's own last line (`Corpus.not_read`), else the install
    command for its format on this install."""
    for d in (corpus.not_read() if hasattr(corpus, "not_read") else ()):
        if d["path"] == path and d.get("do"):
            return "%s - and run again." % d["do"].rstrip(".")
    from .engines import command_for
    from .readers import WORD_XML_EXT
    low = path.lower()
    extra = "pdf" if low.endswith(".pdf") else "docx" if low.endswith(WORD_XML_EXT) else None
    return ("Repair or re-download it - or, when its reader is missing (MissingReader), install it:  %s - and run "
            "again." % command_for(extra)) if extra else "Repair or re-download it, and run again."


def _cipher_cited(a, corpus):
    """K089b: (path, why, do) of a cited file whose INDEXED text is a broken font's cipher - None when there is none."""
    files = set(a.get("expected_files") or ())
    for d in (corpus.not_read() if hasattr(corpus, "not_read") else ()):
        if d["path"] in files:
            return d["path"], d["why"], d["do"]
    return None


def address_check(near_cites, found_path, keymap, packs):
    """Compare the address printed beside a quotation with the file the text was found in."""
    keys = packs.keys(near_cites)
    if not keys:
        return {"status": "NO_NEARBY_CITATION", "keys": []}
    mapped = {k: keymap.resolve(k) for k in keys}
    known = {k: v for k, v in mapped.items() if v}
    if not known:
        return {"status": "ADDRESS_NOT_IN_CORPUS",
                "keys": sorted(packs.label(k) for k in keys)}
    # K228b: MATCHED by a key's HOMES (`KeyMap.homes`), keys read in one order - the label of a file two keys bind no
    # longer depends on the hash seed of a set.
    for k in sorted(known, key=_key_order):
        if found_path in keymap.homes(k):
            return {"status": "MATCHED", "matched": packs.label(k),
                    "keys": sorted(packs.label(x) for x in keys)}
    names = sorted(packs.label(k) for k, v in known.items() if found_path in v)
    if names:
        # K228b: the found file only CITES the rule, whose own file is on disk: the address points at the homes -
        # `fold` asks there first, then the wide ring (`_held_at_homes`).
        out = {"status": "MISMATCH", "keys": sorted(packs.label(k) for k in known),
               "expected_files": sorted({p for k in known for p in keymap.homes(k)}), "names_only": names}
    else:
        out = {"status": "MISMATCH",
               "keys": sorted(packs.label(k) for k in known),
               "expected_files": sorted({p for v in known.values() for p in v})}
    # K104c: the cited keys that resolve NOWHERE ride along (only when there are any, so a row with none is unchanged) -
    # `fold` names them, or a MISMATCH would silently drop the download advice its other neighbour still needs.
    absent = sorted(packs.label(k) for k in keys if not mapped[k])
    if absent:
        out["absent"] = absent
    return out


def repair_anchor_miss(quote, addr, corpus, min_len=0):
    """Is the quotation actually present in one of the files the address points at?

    Returns ``(path, tier)`` where tier is ``"exact"``, ``"dehyph"`` or ``"alnum"`` - the
    strongest containment that held - or ``(None, None)``. This is the measured case where a
    statute's declaration clause was compared against an unrelated regulation and flagged for a
    changed operative word, while the file holding the real provision sat on the same disk.

    🔴 R76: the tier is returned because the three containments are NOT one fact. «Exact
    substring of the cited file» supports VERIFIED; an alphanumeric-only containment supports
    at most PUNCTUATION - and the old single-boolean form let ``fold`` print VERIFIED over an
    alnum coincidence (probe CRIT2, named independently by 12 of 17 panel channels).

    🔴 K012: EVERY file at the address is read, the strongest containment first across all of
    them. It used to read only the first ten, sorted by name - and soft address matching puts
    dozens of files behind one key: in a filed petition's corpus 8 U.S.C. § 1101 resolved to 36
    files and the statute itself was the 14th, so a quotation of § 1101(a)(13)(A) that the global
    search met first in a policy manual chapter was accused of standing at the wrong address
    (FOUND_ELSEWHERE) beside a correct citation. Per-file order also let an alnum hit in an early
    file shadow an exact hit in a later one.

    🔴 K340: no floor of its own (`min_len` 0) - every quotation `check` takes is looked for here, so a FOUND_ELSEWHERE
    that says «NOT there» rests on a search (the module docstring). An empty needle is never «contained».
    """
    n = normalise(quote)
    if not n.strip() or len(n) < min_len:
        return None, None
    texts = []
    for path in addr.get("expected_files") or []:
        try:
            texts.append((path, corpus.text_of(path)))
        except (KeyError, ValueError):
            continue
    for tier, fold_text in (("exact", None), ("dehyph", dehyph), ("alnum", alnum)):
        needle = n if fold_text is None else fold_text(n)
        for path, t in texts:
            if needle in (t if fold_text is None else fold_text(t)):
                return path, tier
    return None, None


def _assembled_at_address(quote, addr, corpus, min_len=0):
    """An ELIDED quotation re-checked inside the files at the cited address: ``check()``'s own
    question (one file holding every fragment, in order) and its own verdict on what the gaps
    hide (``verify.elision_verdict``). Returns ``(path, verdict, detail)`` or ``(None, None, None)``.

    🔴 K012: `repair_anchor_miss` tests the WHOLE quotation, and a quotation with an ellipsis is
    never contained whole anywhere - so every ASSEMBLED quotation the global search met first in
    another document was accused (FOUND_ELSEWHERE) even when its fragments stand in order in the
    cited statute. Measured in a filed petition: «All aliens... who are applicants for
    admission...» beside a correct 8 U.S.C. § 1225(a), found first in the enacting public law.
    K340: no floor of its own, as `repair_anchor_miss` - the fragments and their gaps are judged as `check()` judges
    them anywhere in the corpus (`elision_verdict`), only in the cited files.
    """
    n = normalise(prepare_quote(quote))
    parts = ellipsis_parts(n, 10)
    if len(n) < min_len or len(parts) < 2:
        return None, None, None
    one, offs = corpus.all_in_order(parts, restrict_to=set(addr.get("expected_files") or []))
    if not one:
        return None, None, None
    v, why = elision_verdict(one, parts, offs, corpus, [p for p in parts if len(p) < 25])
    return one, v, why


def _decision_fetch(keys, keymap):
    """K043b: «Download it» named no place - the drafter of a filed letter was sent to download an I&N decision with
    no word of where EOIR keeps it. For each cited I&N decision no file in the sources IS, the command for EOIR's own
    PDF (`suggest`, from EOIR's list - never a URL built from the address). K041: a Policy Manual chapter gets its page's
    `fetch` command and the intake that files it. Other kinds keep the line as it was."""
    from .eoir import download_notes
    from .suggest import suggest_for_key
    cmds = []
    for k in sorted(k for k in keys if k and k[0] == "indec" and not keymap.resolve(k)):
        s = suggest_for_key(k)
        if s and s.command and not any(c.startswith(s.command) for c in cmds):
            # K043f (A13): the command alone - a volume 8-22 PDF downloaded through this line stayed unknown to
            # `check` (its file prints no citation; the block's rename advice never reached this line), and an ID
            # written as the page was fetched with no word that the page was wrong.
            extra = download_notes(int(k[1]), int(k[2]))
            cmds.append(s.command + (" (%s)" % "; ".join(extra) if extra else ""))
    # K041: a Policy Manual chapter got the bare «Download it» while `fetch` saves its page (a random sample of every
    # volume, OFFICIAL, 2026-12-06): the command, then the intake that files it under the cited address.
    pm = []
    for k in sorted(k for k in keys if k and k[0] == "pm" and len(k) >= 4 and not keymap.resolve(k)):
        s = suggest_for_key(k)
        if s and s.command and not any(c.startswith(s.command) for c in pm):
            pm.append("%s, then krokai intake --address \"%s USCIS-PM %s.%s\""
                      % (s.command, k[1], str(k[2]).upper(), k[3]))
    return ((" - EOIR's PDF: %s" % "; ".join(cmds[:3])) if cmds else "") + (
        (" - USCIS's page: %s (a 403 or a bot wall: save it from a browser into the inbox, `krokai fetch` prints "
         "how)" % "; ".join(pm[:3])) if pm else "")


def _held_at_homes(quote, verdict, path, addr, near_cites, far_cites, corpus, keymap, packs):
    """K228b: a quotation found in a file that only CITES the rule (`address_check`'s «names_only») - the address
    dict that keeps it MATCHED, or None.

    1. `check` asked at the rule's own files in force (superseded editions out - `Corpus.only` keeps no superseded
       mark): clean there, or the verdict it read in the other file -> MATCHED, the row unchanged. That keeps a
       sentence the rule prints too (a reprint, a decision quoting it), a short fragment, an elided quotation and an
       altered one of a reprinted rule where they stood.
    2. Else a citation of the WIDE ring whose own home is the file the words stand in (K127 item 3: the ring's
       direction): a filed petition quotes a Federal Register preamble under that document's heading and its ±140 ring
       holds only the next heading's CFR citation - accused on the near ring alone, the drafter who cited the right
       document read FOUND_ELSEWHERE (private record K228 §3)."""
    near = sorted(packs.keys(near_cites), key=_key_order)
    labels = sorted(packs.label(k) for k in near)
    sup = getattr(corpus, "is_superseded", None)
    cur = [p for p in addr.get("expected_files") or () if not (sup and sup(p))]
    if cur and hasattr(corpus, "only"):
        v2, w2, _d2 = check(quote, corpus.only(cur))
        if v2 in CLEAN or v2 == verdict:
            at = next((packs.label(k) for k in near if w2 in keymap.homes(k)), labels[0] if labels else "")
            return {"status": "MATCHED", "matched": at, "keys": labels}
    for k in sorted(set(packs.keys(far_cites or ())) - set(near), key=_key_order):
        if path in keymap.homes(k):
            return {"status": "MATCHED", "matched": packs.label(k), "keys": labels, "ring": "wide"}
    return None


def _unbound(quote, verdict, path, detail, addr, corpus, keymap, packs, line_cites):
    """K342b: a FOUND quotation no near citation binds - a TRUNCATED_* verdict is judged by its places
    (`verify.cut_by_places`): at the files its own line cites when one holds the words, else by how many cut them."""
    if verdict in ("TRUNCATED_CONDITION", "TRUNCATED_OPENING"):
        homes = {h for k in packs.keys(line_cites or ()) for h in keymap.homes(k) or ()}
        got = cut_by_places(quote, verdict, corpus, homes)
        if got:
            verdict, path, detail = got
    return verdict, path, detail, addr


def fold(quote, verdict, path, detail, near_cites, corpus, keymap, packs, far_cites=None, line_cites=None):
    """Fold the address layer into a text verdict. Returns `(verdict, path, detail, address)`.

    🔴 The address is taken from the NEAR ring only (see ``extract.citation_window``). The wide ring
    stays available to the miss classifier, because a neighbour in the same paragraph tells you
    whether the source ought to be downloaded - but it is not this quotation's address, and treating
    it as one produced accusations against innocent documents in the first build of this layer.

    K228b: `far_cites` (the wide ring's legal citations) is read for one question only - whether a quotation found
    in a file that only cites the near ring's rule stands in a document the wide ring names (`_held_at_homes`).
    K342b: `line_cites` (the legal references on the quotation's own line) - read only when no near citation binds it
    (`_unbound`).
    """
    if not path:
        # 🔴 THE MISS THAT IS NOT A MISS. Until 2026-08-03 the address layer was skipped entirely
        # whenever the text was not located - so a quotation of a source the user simply does not
        # have was graded exactly like one the authority never wrote. `NOT_FOUND`'s own meaning
        # string admitted the ambiguity ("either the source is not downloaded, or invented") and
        # the tool had what it needed to resolve it sitting right there: the citation printed
        # beside the quotation.
        #
        # Measured in the sister project on a real filing: 20 of 37 flagged items were quotations
        # of agency press releases and FAQ pages, whose sources are not in a corpus of law by
        # construction. Two thirds of the list was unactionable, and the genuine misses were
        # hiding in it.
        #
        # 🔴 The guard against this becoming an escape hatch is the `ADDRESS_NOT_IN_CORPUS` test,
        # not a softer word. If the cited authority IS on disk and the words are not in it, that is
        # the fabrication shape and the verdict stays `NOT_FOUND` - said louder, not quieter.
        if verdict == "NOT_FOUND" and near_cites:
            a = address_check(near_cites, None, keymap, packs)
            if a["status"] == "ADDRESS_NOT_IN_CORPUS":
                # 🔴 R77 (#354, orgrok420): "not in the corpus" has two causes and the advice
                # differs. The keymap walks INDEXED files only, so a source that IS on disk but
                # was excluded - a bot wall saved as the chapter, a scan with no text layer, an
                # empty download - read as "not downloaded", and the advice said to download a
                # file the user already has. The exclusion lists know the truth; say it.
                excl = _excluded_match(packs.keys(near_cites), keymap.corpus, packs)
                if excl:
                    p, why, advice = excl[0]
                    return ("NO_SOURCE_ON_DISK", None,
                            "not checked: %s resolves to «%s», which IS on disk but was "
                            "EXCLUDED from the corpus as %s. %s This is not a pass"
                            % ("; ".join(a["keys"]), os.path.basename(p), why, advice), a)
                return ("NO_SOURCE_ON_DISK", None,
                        "not checked: %s is not in your sources folder. Download it and run again "
                        "- this is not a pass%s" % ("; ".join(a["keys"]),
                                                    _decision_fetch(packs.keys(near_cites), keymap)), a)
            if a["status"] in ("MISMATCH", "MATCHED"):
                names = a.get("keys") or []
                cip = _cipher_cited(a, keymap.corpus)
                if cip:
                    # 🔴 K089b: the cited file IS indexed, but its text is a cipher OCR could not repair here - «these
                    # words are not in it» was the loudest fabrication sentence the tool printed, for words that may
                    # stand on its pages. The verdict stays (the corpus cannot prove them); the sentence does not.
                    detail = ("the cited source IS on disk (%s), but %s %s These words may stand on its pages - NOT "
                              "FOUND here is not the shape a fabrication makes until it is repaired. %s%s"
                              % ("; ".join(names), os.path.basename(cip[0]), cip[1], cip[2],
                                 (" - " + detail) if detail else ""))
                else:
                    detail = ("the cited source IS on disk (%s) and these words are not in it%s"
                              % ("; ".join(names), (" - " + detail) if detail else ""))
                # 🔴 K104c: a ring can hold TWO citations - the authority the drafter named (on disk, the words not in
                # it) and a decision cited in the next sentence (not on disk). Probed (K104c, D7) once the Policy
                # Manual's long form was read: «not checked: <the next sentence's decision> … Download it» became this line, and
                # the download advice vanished. The ring cannot tell whose words they are (its direction is unmeasured,
                # BACKLOG K127), so the source that is NOT on disk is named too.
                if a.get("absent"):
                    detail += ("; also cited beside it and NOT in your sources folder: %s - the words may stand "
                               "there: download it and run again%s" % ("; ".join(a["absent"]),
                                                                         _decision_fetch(packs.keys(near_cites), keymap)))
                return verdict, path, detail, a
        return verdict, path, detail, None
    if not near_cites:
        return _unbound(quote, verdict, path, detail, {"status": "NO_NEARBY_CITATION", "keys": []}, corpus, keymap,
                        packs, line_cites)

    addr = address_check(near_cites, path, keymap, packs)
    if addr["status"] == "NO_NEARBY_CITATION":
        return _unbound(quote, verdict, path, detail, addr, corpus, keymap, packs, line_cites)
    if addr["status"] != "MISMATCH":
        return verdict, path, detail, addr
    if addr.get("names_only"):
        held = _held_at_homes(quote, verdict, path, addr, near_cites, far_cites, corpus, keymap, packs)
        if held:
            return verdict, path, detail, held

    # 🔴 R76 — THE REPAIR MAY NO LONGER BLESS BLINDLY. The old form returned VERIFIED for ANY
    # incoming verdict the moment the text was (even loosely) contained in the cited file. A
    # quotation that stops before its proviso is a SUBSTRING of the full provision, and the same
    # provision is reprinted across files with the same proviso - so the repair was discarding
    # TRUNCATED_CONDITION on the strength of the very containment that truncation guarantees.
    # Probe CRIT2: check=TRUNCATED_CONDITION -> fold=VERIFIED at the cited file. Named
    # independently by 12 of 17 panel channels; kimik3 and ordeepseek added that the repaired
    # path also bypassed the superseded-edition wrapper, which runs inside `check()` on the
    # PRE-fold path only. Now: the completeness questions are re-asked AT the cited file, the
    # edition question is re-asked at the repaired path, a DANGEROUS verdict upgrades only on
    # EXACT containment, and the containment tier caps the verdict it can produce.
    repaired, tier = repair_anchor_miss(quote, addr, corpus)
    # 🔴 K028: an older edition behind the same address must not win over the current one - the
    # unchanged text of a revised provision is in both, and the old file is tried first whenever its
    # name sorts first. Ask again with the superseded files blanked (Corpus.current_view).
    if repaired and getattr(corpus, "is_superseded", None) and corpus.is_superseded(repaired) \
            and hasattr(corpus, "current_view"):
        r2, t2 = repair_anchor_miss(quote, addr, corpus.current_view())
        if r2:
            repaired, tier = r2, t2
    if repaired:
        n = normalise(quote)
        matched = {"status": "MATCHED", "matched": "after binding", "keys": addr["keys"]}
        if tier == "exact":
            tp, _lim, ttail = truncated_condition(n, corpus, restrict_to={repaired})
            if tp:
                return ("TRUNCATED_CONDITION", repaired,
                        "at the cited address the source continues: «%s…»" % ttail, matched)
            lp, bad, cut = leading_cut(n, corpus, restrict_to={repaired})
            if lp:
                return ("TRUNCATED_OPENING", repaired,
                        "at the cited address, immediately before it: «…%s» (governing "
                        "words: %s)" % (cut, bad), matched)
        if getattr(corpus, "is_superseded", None) and corpus.is_superseded(repaired):
            return ("SUPERSEDED_EDITION", repaired,
                    "the cited address resolves to «%s», which the law register marks as "
                    "SUPERSEDED - see the revision report" % os.path.basename(repaired), matched)
        if tier != "exact" and verdict not in ADDRESS_CLEAN:
            detail = (detail + " · " if detail else "") + (
                "the words also appear (%s containment only) in the cited «%s» - a loose match "
                "may not clear a %s verdict; read the cited file yourself"
                % (tier, os.path.basename(repaired), verdict))
            return verdict, path, detail, addr
        candidate = {"exact": "VERIFIED", "dehyph": "TYPESETTING", "alnum": "PUNCTUATION"}[tier]
        if verdict != candidate:
            detail = ("%s at the cited address «%s» (%s containment); the global anchor pointed "
                      "at «%s» - the previous verdict %s was an anchor miss"
                      % ("correct" if candidate == "VERIFIED" else "present",
                         os.path.basename(repaired), tier, os.path.basename(path), verdict))
        return candidate, repaired, detail, matched

    if verdict == "ASSEMBLED":
        # K012: the elided quotation re-checked AT the cited address - see `_assembled_at_address`.
        one, v2, why = _assembled_at_address(quote, addr, corpus)
        if one and getattr(corpus, "is_superseded", None) and corpus.is_superseded(one) \
                and hasattr(corpus, "current_view"):
            o2 = _assembled_at_address(quote, addr, corpus.current_view())     # K028, as above
            if o2[0]:
                one, v2, why = o2
        if one:
            matched = {"status": "MATCHED", "matched": "after binding", "keys": addr["keys"]}
            if getattr(corpus, "is_superseded", None) and corpus.is_superseded(one):
                return ("SUPERSEDED_EDITION", one,
                        "the cited address resolves to «%s», which the law register marks as "
                        "SUPERSEDED - see the revision report" % os.path.basename(one), matched)
            note = ("the fragments stand in order at the cited address «%s»; the global anchor "
                    "pointed at «%s»" % (os.path.basename(one), os.path.basename(path)))
            return v2, one, (why + " · " if why else "") + note, matched
    # K228b: a file that only CITES the rule is named as such - its name alone (a decision, a Federal Register rule)
    # reads like the source the citation means.
    only = ((", a file that only CITES %s - not the rule's own text -" % "; ".join(addr["names_only"]))
            if addr.get("names_only") else "")
    if verdict in ADDRESS_CLEAN:
        # K340: said only after the repair above searched the cited files - at every length `check` takes.
        detail = ("found verbatim in «%s»%s but the address printed beside it (%s) points at %s - "
                  "and the string is NOT there%s"
                  % (os.path.basename(path), only or ",", "; ".join(addr["keys"]),
                     "; ".join(os.path.basename(b) for b in addr["expected_files"][:3]),
                     ("" if not detail else ". Previously: " + detail)))
        return "FOUND_ELSEWHERE", path, detail, addr

    detail = (detail + " · " if detail else "") + (
        "address mismatch: cited %s, found in «%s»%s"
        % ("; ".join(addr["keys"]), os.path.basename(path), only.rstrip(" -")))
    return verdict, path, detail, addr
