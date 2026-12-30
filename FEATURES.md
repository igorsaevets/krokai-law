# Every feature, and the mistake that paid for it

This file is the complete function-by-function reference. It is organised around a rule the project
it grew from applies to itself:

> **A rule whose reason has been lost gets simplified back out six months later by someone who
> cannot see what it was for.**

So nothing below is described only by what it does. Each entry says **why it exists**, and where a
number appears it was measured on real documents, not estimated. Where something is unknown or
unverified it says so.

**Contents**

[The core claim](#the-core-claim) ·
[normalize](#normalize) · [extract](#extract) · [readers](#readers) · [corpus](#corpus) ·
[verify](#verify) · [address](#address) · [citation packs](#citation-packs) ·
[bank and queue](#bank-and-queue) · [library](#library) · [sidecar](#sidecar) ·
[redact](#redact) · [prompts](#prompts) · [mutations](#mutations) ·
[config](#config) · [run and report](#run-and-report) · [hooks](#hooks) · [install](#install) ·
[selftest](#selftest) ·
[The incident log](#the-incident-log) · [What is deliberately not covered](#what-is-deliberately-not-covered)

---

## The core claim

A model was asked to open a federal regulation and quote it. It fetched the correct page, attached
a correct link to the correct URL, and invented the text of the rule. Occurrences of the invented
sentence in the live regulation: **zero**. Not one fragment — the three distinctive phrases in it
returned 0, 0 and 0, and 0 again in the neighbouring title that might have contained them.

Every "did the AI check its sources" audit called that answer **1/1 grounded, clean**, because such
audits check delivery of a page and not the presence of words.

Two reviewers had predicted exactly this mode before it happened — *"URL attachment confirms context
delivery; it does not guarantee quote verbatim fidelity"* — and one asked for precisely this
program: *"a postprocessor that independently opens primary sources and compares quoted spans byte
for byte."*

Everything here follows from that.

---

## normalize

`krokai/normalize.py` — the single text normaliser. **There is exactly one.**

### Why one

In the source project the normaliser was retyped three times in a single day — once in a probe
script, once in a hook, once in an end-of-round checker — and **each copy forgot a different
transform**. Three false alarms in one session, on quotations that were perfectly correct.

A false alarm in a verification tool is not cosmetic. It is the failure mode that kills the tool: a
check that cries wolf is ignored within a week, and then it catches nothing.

### The contract

May change **whitespace, hyphenation, typography**. May never change **letters, digits, word
order**. Everything it forgives is a rendering difference; everything it refuses to forgive is a
difference in the text.

### `normalise()`

| transform | the incident |
|---|---|
| collapse all whitespace | `"on March\n9, 2020"` made a true quotation return zero hits and nearly inverted a conclusion |
| heal a hyphen **at a line end only** | raw Federal Register text carries `on-\nline`, not `on-line`; a verification script produced a false NOT FOUND on a correct quotation |
| fold smart quotes, dashes, non-breaking spaces | a model re-types `"` as `"`; the words are perfect and a byte comparison fails |
| strip `[[Page NNNNN]]` | printers' page markers sit **inside** a sentence in GPO text |

🔴 **The hyphen anchor is the whole point.** The naive version was a blanket `replace("- ", "-")`
and it silently corrupted the corpus: real English contains `pre- and post-production` — hyphen,
space, same line — which the blanket rule welded into `pre-and post-production`. Four independent
reviewers flagged it; checking the actual corpus proved them right. Anchoring to `\n` fixes the
first case and cannot touch the second.

### `strip_markdown()`

Removes formatting applied *inside* a quotation (`**bold**`, backticks, link syntax), provenance
tags, and quotation-mark wrappers.

- **Provenance tags.** A review brief requires channels to tag each claim `[OPENED]` / `[SNIPPET]` /
  `[MEMORY]`. Those land inside the quoted span. The first run flagged four verbatim regulatory
  passages as ALTERED for this reason alone.
- **`[sic]` and `[so in original]` are both stripped.** This lets a project use the Bluebook form
  *inside* the quotation marks for filings and a bracketed note *outside* them for internal files —
  two conventions, neither of which breaks verification.
- 🔴 **Asymmetric wrappers too.** A span cut out of a longer sentence keeps only its closing
  guillemet, and that one character was enough to report good quotations as ALTERED across a whole
  first run.

### `strip_scrape_artifacts()`

Removes a web scraper's leavings from a **corpus** file before indexing it.

🔴 **Why it is separate from `strip_markdown`, and why the asymmetry was a real bug.**
`strip_markdown` runs on the *quotation*. For a long time the corpus went through `normalise` alone,
which does not touch link syntax. Agency policy manuals obtained by scraping carry
`[link](https://…)` and `[\[14\]](https://…#footnote-14)` **mid-sentence**, and such manuals footnote
nearly every proposition — so a genuinely verbatim multi-sentence quotation *could not match*.

It surfaced the right way round: the tool flagged two entries that had just been banked from an
opened source. The flags were real; the cause was the corpus.

🔴 **Why not simply reuse `strip_markdown` here:** it also strips `*`, and CFR and Federal Register
texts use `* * *` as the omitted-text marker. Deleting those would silently weld unrelated
provisions together — a corpus corruption far worse than the false alarm being fixed.

🔴 **Two scrape vintages, two different strings.** One writes `[\[14\]](https://…#footnote-14)`, a
later one `[**[14]**](#footnote-14)`. Matching only the first left the second in place — which turned
a corrected quotation into a *worse* verdict after a real fix. And the anchor text itself contains
`]` in both, so a `[^\]]` character class can never match it; a bounded non-greedy `.` is required.
Measured: the class form left the marker untouched and the fix looked like it had done nothing.

### `alnum()` · `dehyph()` · `latin_share()` · `is_mostly_cyrillic()` · `ellipsis_parts()`

- **`alnum`** — letters and digits only. Used for exactly one purpose: separating *"the words are
  right, the punctuation drifted"* from *"the words are wrong"*. It never promotes anything to
  verified. 🔴 Stated limitation: it cannot distinguish `no table` from `not able`.
- **`dehyph`** — heals justification hyphens, applied to **both sides** and never stored. It also
  heals hyphen-plus-space, which `normalise` deliberately does not: in prose `pre- and
  post-production` must survive, but in text extracted from a **PDF** the space after a
  justification hyphen is the extractor's artefact. Measured on a published reporter that renders
  `pre- sented`, where a byte-correct quotation came back NOT FOUND. Safe because both sides get the
  same treatment.
- **`latin_share`** — 🔴 the obvious implementation shipped and was wrong. The first version required
  40 **consecutive** latin letters, which never occurs in English because words are separated by
  spaces. The check silently returned "0 quotations" on a file full of them.
- **`ellipsis_parts(minlen)`** — 🔴 `minlen` is a parameter, not a constant, for a measured reason. A
  fixed floor of 25 **silently discarded** shorter fragments, and the surviving fragments were then
  checked "in order" *across* the discarded one — so a middle fragment could be absent from the
  source entirely while the quotation still read clean.

---

## extract

`krokai/extract.py` — pulling quoted spans out of your own document. The half nobody expects to be
hard.

### `blocks()` — a block is a **paragraph**, not a line

Markdown wraps a quotation across lines, and a line-based extractor sees the wreckage:

```
> "Family ties to the United States
> and the closeness of the underlying relationships" · "Length of lawful residence...
```

Line two on its own looks exactly like a mangled quotation. The first run reported four of these as
ALTERED. Every one was verbatim correct in the source.

**Table rows stay separate.** Joining them would let a quotation match across two cells, inventing
the opposite error.

### `_split_blockquote()` — one line is often not one quotation

Three shapes measured on real files:

```
«A» · «B»                              two quotations joined by our own bullet
"text." Matter of Blas, 15 I&N Dec.    a quotation followed by its citation
> «text» — and our own gloss            a quotation plus commentary
```

Treating the whole line as one quotation makes all three fail against a real source, and **that
failure is indistinguishable from fabrication**.

### Callout suppression

🔴 Found on the very first real run of this toolkit: its own quote-bank template puts house rules
inside a `>` block for emphasis, and the whole block was extracted as a quotation of law and reported
NOT FOUND — *a false alarm manufactured by the tool's own template.*

A blockquote containing a markdown **heading** is a callout, not a quotation. The test is
deliberately narrow: `## ` essentially never appears inside quoted statutory text, whereas numbered
lists inside quoted statutes appear constantly — so a heading is the signal and a numbered list is
**not**. Quoted spans *inside* the callout are still extracted.

### `citation_window()` — two rings, and the difference matters

- **near (±140 characters, and not inside the span)** is the quotation's **address**.
- **far (±400)** is used only to classify a *miss*.

🔴 A reference *inside* the quoted text is part of the quoted text — it is what the source cites, not
where the source lives. Measured: `"...limits stated in 8 C.F.R. § 214.2(f)(6)"` inside a quotation
from an agency newsletter bound that quotation to part 214, and the resulting mismatch was an
accusation against an innocent document.

---

## readers

`krokai/readers.py` — getting text out of a file without silently losing part of it.

### `read_pdf()` — two engines, and keep the one that did not break words

Two defects, and the second hid behind the first.

1. **A dead extraction.** Easy to detect: near-zero characters.
2. 🔴 **A complete but word-broken extraction** — `resu lt`, `unauthor ized`, `per iod`. This passes
   a "did we get text" gate and gets **cached**. Cross-engine count over a real 66-PDF corpus:
   **four files where the first engine reports MORE alphabetic tokens than the second**, i.e. it
   split words. The worst was a controlling court of appeals opinion at **3 295 tokens against
   2 179 — 51 % inflation** — and that case was one of three the whole argument rested on.

Why it matters beyond tidiness: a verbatim quotation crossing such a break degrades to a
punctuation-level verdict rather than a loud miss. But a degraded verdict is exactly what invites
*"must be an extraction artefact"* — **and that phrase is a conclusion, not an explanation.** It is
the bin where real errors hide.

**The test:** fewer alphabetic tokens over the same pages means fewer split words, so the engine
reporting fewer tokens is the better reading.

🔴 **A near-empty result is never cached.** An earlier version wrote the empty result and keyed the
cache on `(path, size, mtime)`, so installing the second engine tomorrow changed nothing — the
poisoned entry would be served until the *file* changed, which for a downloaded statute is never.

### `read_docx()` — body **plus** a raw-XML pass

The popular one-liner drops **tables silently** — measured at **−10 % of the text** on a real set of
case files — and also headers, footers, footnotes and unaccepted revisions. Those are precisely
where a citation likes to sit: a footnote *is* the pincite.

### `read_any()` — entity unescaping is not cosmetic

🔴 Official XML stores the section sign as `&#xA7;`. Without unescaping, `§ 103.2` in the corpus
becomes `S 103.2` while the quotation still says `§ 103.2`, and a provably correct quotation cannot
be found. That single defect depressed a whole verification run's numbers and inflated its
"extraction artefact" bin.

### `no_text_layer()`

🔴 Reported to the human and **never** solved by asking a language model to read the scan. Not
squeamishness: a model transcribing an image produces plausible text, the plausible text becomes a
quotation, and the quotation is then treated as the primary source. The failure is silent and it
contaminates the one artefact the system exists to keep clean.

🔴 **A stub is more dangerous than a missing file.** A 1.8 KB placeholder where a 60 KB chapter
should be still *looks* downloaded: the index counts the topic as covered, and every quotation from
it fails in a way that blames the quotation.

---

## corpus

`krokai/corpus.py` — every primary source you have, indexed for exact search.

### 🔴🔴 The one rule that makes the tool mean anything

**The corpus contains primary sources and nothing else.** Break it and the tool keeps running, keeps
printing numbers, and the numbers become flattery — a quotation copied from your own memo verifies
against your own memo, and a mistake made once **validates itself forever**.

Measured twice, in opposite directions:

- One analytical file had been filed inside a statutes directory. Quotations copied out of it
  verified against it. The score read **87.2 %** where the honest figure was **75.6 %**.
- Nobody had checked the other side. The tool's **own archived report** had been filed into the
  drafts directory, so it was re-verifying its own output: **1 443 of 1 606 misses came from that one
  file.**

So files are screened **per file, not per directory**, and every exclusion is printed. A wrongly
excluded statute must be visible immediately, not discovered three rounds later.

🔴 **A name pattern cannot keep up with names.** Tier D was first detected by filename; one hour
later the tool's own report went back into tier C because it had been archived under a title the
pattern did not know. The generator now **stamps** what it writes and the walker reads the stamp.

### Three parallel indexes

`joined` (exact) · `ajoined` (alphanumeric only) · `hjoined` (hyphens healed). One string per index
with a `\x00` separator, ownership recovered by bisecting the offset table. `\x00` is not
alphanumeric and appears in no real document, so **a match can never straddle two files** — which
would invent a sentence that exists in neither.

### `all_in_order()` — three defects in the obvious version

1. 🔴 **One document, not "the corpus".** Searching each fragment across the whole corpus and calling
   it a match welds two unrelated authorities into a sentence that exists in neither.
2. 🔴 **The first occurrence is the wrong occurrence.** `str.find` returns the earliest hit anywhere,
   and one provision is quoted in several preambles, so the earliest hits of different fragments
   legitimately land in different files. **Measured cost: 26 false accusations against 4 real ones.**
3. 🔴 **Non-overlapping.** Advancing the cursor by one character let fragment N+1 start *inside*
   fragment N and still count as after it. Measured impact at the time: **zero cases** — which is
   exactly why it had to be fixed then rather than after it mattered.

### `window()`

🔴 Both ends clamped to the file. An earlier version clamped only the low end, so a window near the
end of a document ran past the separator and quoted the *next* document as though it belonged to
this one. Confirmed by execution, not by reading.

---

## verify

`krokai/verify.py` + `krokai/verdicts.py` — one quotation in, one verdict out; the vocabulary is
`verdicts.ORDER`, and the count is deliberately not written here (this line said "fifteen" while
`ORDER` held eighteen — a number in prose is a claim with no error signal).

### Why a vocabulary and not PASS/FAIL

Because the interesting failures are not "the quotation is missing". They are the ones where **the
strings match and the meaning does not** — and a two-valued checker answers those with a cheerful
green.

Three verdicts exist solely because a pass/fail tool said VERIFIED about a defect heading for a
filing:

- **`TRUNCATED_CONDITION`** — exact substring, and the source *continues* with the clause that limits
  it. **10 of 592 already-verified quotations**, one in a document about to be filed:
  ours `...inadvertence, oversight, or neglect on the part of the DSO` /
  source `..., but do not include instances where a pattern of repeated violations...`
  A substring test cannot express *completeness*, so completeness got its own test.
- **`ELLIPSIS_HIDES`** — all fragments present, in order, in one document, and the **elided span**
  narrows the rule: ours `the statutory exemptions created by Congress ... continue to exist` /
  source `...created by Congress FOR CERTAIN [named] APPLICANTS FOR ADJUSTMENT OF STATUS continue to
  exist`.
- **`FOUND_ELSEWHERE`** — the words are in the corpus, verbatim, but not in the document whose
  address stands beside them.

### The decision tree

An exact match is tested first and then **immediately interrogated for completeness**, because "it
is an exact substring" is the answer that hides the two most expensive defects. Then the near-miss
classifiers, cheapest first.

🔴 **Order within the near-miss classifiers is deliberate.** The hyphen test runs *before* the
punctuation test. Folding hyphens is a strict subset of what the alphanumeric index forgives, so a
hyphen-only difference matches both — and if the looser test runs first it wins, and the user is told
*"punctuation drifted"* (your problem) instead of *"the source is line-broken"* (the corpus's
problem). Same evidence, opposite instruction. Narrower diagnosis first. Caught by this toolkit's own
self-test.

### `word_diff()` — 🔴🔴 the 85 % threshold was killed by arithmetic

A percentage cannot see negation. A 50-word quotation yields 45 overlapping 6-word shingles;
inserting **one** word breaks at most 6 of them, so 39/45 = **86.6 %**, which clears an 85 %
threshold. That is how `shall` → `shall not` was filed under *"typesetting artefact"*. All four
independent reviewers flagged the same threshold; the arithmetic settled it.

**Shingles now only locate. Classification is word-level.**

🔴 **The head/tail hole.** An earlier version kept only differences *between* the first and last
anchor, to ignore the source window's overhang — which also hid every change in the quotation's own
**tail**, the single most valuable diagnosis the tool produces. All four reviewers stated the bug too
broadly ("blind to changes at the start"); **running the test showed the start is caught and only the
tail is invisible.** Nobody separated those two cases by reasoning about it.

🔴 **The overhang (K185).** Keeping the edges meant comparing the quotation's first or last words with
the whole window the source runs past it. When an edge word differed, every «and», «or», «not» and
section number of the next (or previous) sentence was named as an operator word the quotation changed —
OPERATOR over words the quotation never held. Worse and silent: a first word replaced by a common word
(«the») could align with that word in the previous sentence, the source's own first word dropped out of
the comparison, and «No alien shall …» quoted as «The alien shall …» read TYPESETTING — clean. The
words before the first and after the last aligned run are now compared with **as many** source words
next to it: a changed edge word reads ALTERED / PARTIAL, a reversed operator word at an edge reads
OPERATOR naming that word, and no changed edge reads clean. Left: a word *added* at an edge is compared
with the source word next to it, so an «and» right after the quotation can still be named.

🔴 **A changed token carrying a digit is never typography** — a date, a threshold, a paragraph
number. `for the 2021-22 academic year` had been scored a minor difference.

🔴 **A two-word entry in a single-token list is dead code that reads like a safety net.** `"shall
not"` sat in the operator set, which compares one token at a time, so it could never match anything.
`shall` and `not` each fire on their own, and that is what actually protects the sentence.

### `truncated_condition()` — two signals, both required

The quotation must **not** end at a sentence boundary, **and** what follows must open with a limiter.
Either alone cries wolf. Checked at **every** occurrence, because the same sentence lives in several
preambles and the first hit is not necessarily the copy that was quoted.

A limiter is not only a conjunction (K182). «Peer reviewing for a scholarly journal, as evidenced by a request from
the journal to the person to do the review» stops before «, accompanied by proof that the review was actually
completed» - the condition that makes an invitation evidence of judging. The tail words were measured where a
quotation can stop on a law shelf fetched from its publishers, each candidate's fires read: conditions and proofs
(«accompanied by», «as evidenced by», «so long as», «until» …), caps and carve-outs («not to exceed», «with the
exception of», «excluding», «solely» …), a conjoined requirement («, and must …»). A carve-out the source puts in
parentheses - «(other than …)», «(unless …)» - is read too; a two-word aside («(if any)») is not. Words whose fires
mostly narrow nothing stay out: «along with», «in addition to», «as demonstrated by», «given that», «in the absence
of» (it opens the NEXT clause), «upon», «within». The list and the counts live beside `LIMITER_RE` in `verify.py`.

### `leading_cut()` — two calibrations, both measured

🔴 Accepting *any* operator, including `and` and `or`, produced **254 hits** — noise, not findings.
Only a **negation** reverses what follows it. And it must be **near**: six tokens, not fourteen, or a
`not` at the head of a long clause claims a span it does not govern.

K342b: **«including, but not limited to:» is not a negation** — it opens a list, and the quoted words are
one of its items. The idiom's words are masked inside the same six-token window, so a real `not` beside
them is still read. And **a quotation no citation binds is judged by its places, not by the first one**:
both tests return the first of up to 40 places that cuts the words, so a phrase standing in many
decisions read «cut» because a few use it in a negative finding. When the quotation's own line cites a
file that holds the words, that file decides; otherwise it is cut when at least half of its places cut
it (a cleared row reads `VERIFIED` and says how many of the places krokai read - 40 at most - cut the
words). A quotation its citation binds is
judged at that file, as before (`address.fold`).

### `wrong_speaker()`

A rulemaking preamble quotes objections it then rejects; a decision recites the losing party's
argument. Quoting those as the authority's holding is common. **Advisory, not blocking** — quoting a
commenter *and saying so* is legitimate, and a blocking verdict there would be a false alarm.

### `ALTERED` upgraded to `OPERATOR`

🔴 **An improvement over the original.** The original returned ALTERED and stopped. ALTERED is true
but nearly useless — *"something after the halfway mark differs"*. If the thing that differs is `not`,
the reader needs to be told **that**. The word-level comparison now runs at the anchor and upgrades
the verdict. Caught by the self-test: an inserted negation was being reported as ALTERED.

### `SCATTERED` is not clean

🔴 A slip in the first draft of `verdicts.py`, caught by an invariant the self-test asserts: every
verdict must be in **exactly one** of the dangerous/clean lists. `SCATTERED` was in both. Every
sentence being verbatim while they are not adjacent in the source is a **defect**: it presents as one
continuous passage something the authority never wrote as one.

---

## address

`krokai/address.py` — *"found in the corpus"* is not the claim *"found where you said"*.

Measured: a quotation of a signature statute was compared against a completely unrelated regulation
and flagged for a changed operative word. The quotation was perfect; the file holding the real
provision sat on the same disk.

### Four outcomes, and "could not tell" is one of them

`MATCHED` · `MISMATCH` · `NO_NEARBY_CITATION` · `ADDRESS_NOT_IN_CORPUS`

The last two exist so that *"I could not check"* never quietly renders as *"it checked out"*. For a
document that gets filed, `NO_NEARBY_CITATION` means **do not award a green** — not because something
is wrong, but because nothing can be verified about an address that was never written down.

### Deliberately lazy matching

A policy manual chapter reprinting a regulation contains that regulation's number, so it passes as an
acceptable home — same words, same agency. What gets caught is the provable case: a file in which the
cited provision is **not mentioned at all**. An accusation is made only where it can be demonstrated.

The softness ends where the rule itself is on disk (K228b). A file that only cites a CFR part or a U.S. Code
section — a decision, a Federal Register rule, a manual chapter — is its home only while no file that IS the
rule sits beside it (named for it, or printing its own section heading in the first 8 000 characters). With
the rule on disk, words found only in the citing document, quoted under the rule's citation, read
`FOUND_ELSEWHERE`, the document named as one that only cites the rule — unless the rule's own file holds
the words too, or a citation in the wider ±400-character ring names the document they stand in.

**Which places and citations address a quotation (K342b).** A quotation standing in several drafts is one
row, and its near ring was pooled over all of them. Now a research note (tier C) addresses it only when no
tier A / B place carries the words — noise in research notes never alarms what is filed — and a place whose
own line carries a legal reference inside the near ring takes its citations from that line, not from the
next line's anchor. A line that cites nothing keeps the whole near ring: a citation standing under the
words, or above them as a heading, still binds them (K179b).

**Each filed place answers for itself (K328).** The same rule now covers everything the filing decision reads
from a row: the exhibits asked, the kind of a quotation the law does not hold and its attached citations come
from the tier A / B places when the words stand there - a research note neither vouches for the filed text nor
alarms it. And every filed place that cites an exhibit is answered by THAT exhibit: under `--filing` a
quotation passes only when each place's own exhibit holds the words, so a guide, a second letter or a later use
in the same letter citing the right exhibit no longer clears a place citing the wrong one; REPORT.md names the
place («cited at case/letter.md:9»). A place that cites no exhibit adds no claim. The law address inside the
filed tiers and words found in a law file under an exhibit citation are measured next (K328b).

**Law words cited to an exhibit are asked of that exhibit (K444b).** A filed sentence that quotes a rule's words
and cites «(Exhibit B-1)» as their source passed `--filing` the moment a law file held them - B-1 was never opened.
Now a quotation the law corpus holds is asked of each exhibit its filed places cite as the words' source, and under
`--filing` that exhibit answers for it: held clean - a pass; not in the exhibit's text - «law words cited to an
exhibit», to fix, with advice to cite the law right after the words or the exhibit that holds them (never to edit
a correct quotation of the law); a picture, an OCR layer, no file, no record line - not checked. A quotation with a
law citation AND an exhibit citation keeps its law verdict and adds the exhibit's answer. REPORT.md names the law
file beside each exhibit answer. And a fact marker whose sentence states no date, amount or number compared nothing:
a letter of only such sentences reads «nothing filed» under `--filing`, not a pass.

**`close` knows when the last check stopped matching the matter (K445).** `close` reads the record of the last
`check` instead of running it, and the record now binds what a filing decision rests on besides the drafts' bytes:
the fact bank (a change under either profile asks for a new check) and, under `--filing`, the list of files in the
filed and guide folders that `check` reads or names - a file added, gone or changed, a .pdf included. A filed
document the check read that is gone, or a new one holding a fact reference, needs a new check under both
profiles; a damaged record is never read as «nothing to fix»; and under the default profile a red fact reference
the check read keeps the last line from saying ALL CLEAR.

**Every place a quotation stands quoted (K278).** A file that quotes the same words twice is read at both
places: each quoted place is a site of its own (`sites[]` in result.json: `file`, `line`, `at`), so the
citation printed beside the second place joins the address, its pincite is compared with the printed
page, the exhibit it is attached to is asked, and the subsection it cites is read there. A letter kept as
sections and the same letter assembled read a quotation repeated across them alike. REPORT.md's «Used in»
names each file once with the lines of its places; a pincite is named at `file:line`.

### Anchor-miss repair, at every length `check` takes

If the global search landed in file X while the cited address points at file Y, the text is re-tested
inside Y. If it is there, the verdict is repaired with an explicit note that the previous one was an
anchor miss.

🔴 **No floor of its own (K340).** The repair used to start at 60 characters - one reviewer's guard
against a short stock phrase standing in the cited file by coincidence - while `check` takes quotations
from 45. Between the two, a quotation was never looked for at its own address, and `FOUND_ELSEWHERE`
said the words were NOT there anyway. On a real petition, correct short Policy Manual quotations read
red that way. A stock phrase is not a matter of length (longer quotations the repair finds stand in
many files too), so every quotation `check` takes is now searched at its cited address, with the same
tiers, before `FOUND_ELSEWHERE` says it is not there.

🔴 **The first build of this layer accused the innocent** — it bound quotations to citations within
±400 characters and to citations *inside* the quotation itself. It was recalibrated and the whole run
repeated **before** the numbers were shown to anyone, because a report where a third of the
accusations are false teaches the reader to skim.

---

## citation packs

`krokai/citations.py` + `packs/*.json` — how the toolkit recognises the address of a rule.

What ships (`krokai packs` lists it): **`us-federal`** (CFR, U.S. Code, Federal Register, federal courts, public laws),
**`us-immigration`** (INA, USCIS Policy Manual, FAM, I&N Dec., *Matter of*, numbered policy memos,
legacy HQ memoranda), **`us-tax`** (IRC, Treasury regulations, revenue rulings and procedures,
notices, Tax Court, private letter rulings).

`us-tax` ships as a second worked example so that *"packs are pluggable"* is a demonstrated claim and
not a promise; `us-california` (the California Education Code) ships beside them.

**Every shipped pack is loaded by default (K192).** `krokai init` wrote `us-federal` alone, and a USCIS petition's
I&N Dec. and Policy Manual citations were then strings no pack knew — no address, a miss filed as «evidentiary».
`init` now writes every pack that ships (a self-test pins the list to the packs directory, so a new pack is a
decision). A matter made earlier keeps its own list; `check` names each shipped pack it does not load whose
citations stand in the drafts (console, REPORT.md, result.json `packs_not_loaded`), a miss attached to such a
citation says so in its row, and `doctor` lists the packs not loaded. Advisory only: no verdict, no exit code.

### The alias table

🔴 Two citation systems name the same provision — an act section number and a code section number.
Without the mapping they are simply different addresses, and a correct pincite reads as a mismatch.
In the original project **exactly one reviewer of four** supplied that table; nobody else noticed it
was missing.

Where the section numbers are identical and only the title differs (`I.R.C. § 162` = `26 U.S.C.
§ 162`), a pack omits the map and the captured value passes through.

### File matching is declarative

Per-kind probes: flattened-filename tokens, body regexes with minimum counts, and a **negative
guard**.

🔴 The negative guard exists because of a specific near-miss: in an agency manual, *volume 7 part A
chapter 8* and *volume 7 part B chapter 8* are different chapters that share a number, and one of
them was the entire argument. If the file's own header names a part and it is not yours, the file is
rejected before any other test. Three independent reviewers named this on the same day.

Filenames are compared **flattened** (lowercase, `-`, `_` and spaces removed) because real downloads
are named `8CFR-part-214-ecfr-2026-07-29.xml`, `8cfr_214.xml` and `8 CFR 214.xml` interchangeably,
and a naming convention is not a fact about the law.

### `is_primary()`

Splits a miss into *"the source must be on this disk"* and *"this was never going to be on this
disk"*. Measured on a real corpus: of **1 606** misses, **625** were tool output, **479** legal,
**502** evidentiary. One number, three meanings — and filing all three under one heading is how a
real fabrication hides in a pile of shrugs.

### One deliberate curiosity

`us-tax` recognises private letter rulings **on purpose**, and labels them
`(NOT precedent - IRC 6110(k)(3))`. Seeing one in a draft is the point.

---

## bank and queue

`krokai/bank.py` — two files that do opposite jobs.

**The bank is a decision.** *This quotation matters, here is its address, here is where the source
sits on disk, here is how to re-check it in a minute, and here is what it does NOT prove.* A person
decides it; since 0.12.0 the writing hand is the gatekeeper below. No hook ever writes to it —
entry happens only at a person's explicit command.

**The queue is a list of undone work.** A hook writes it after every turn.

### 🔴 `bank add` — the write gatekeeper (0.12.0)

The header said *"verbatim only"* and nothing enforced it. The source project measured what
enforcement-by-instruction is worth: an assistant re-typing six banked quotations by eye lost two
markers of six — a model **produces** text, it does not copy it. So the gatekeeper takes two
anchors, the opening and the closing words, and writes the **slice of the source between them**:
the quotation is never in the arguments, so there is nowhere to mistype it.

The guarantees are construction, not effort: the start anchor must be **unique** in the file; a
repeated end anchor is **refused with every occurrence listed** — `--to-nth N` chooses explicitly
and stays in the command history — because silently taking the first occurrence is exactly how a
condition at the end of a provision is lost. The slice's edges are printed **plus what the source
says next**, with a warning when the continuation opens with a connector. The verifier runs
**before** the write, and a verdict outside `CLEAN` refuses it — a slice that stops one clause
short of `except as provided…` comes back `TRUNCATED_CONDITION` and is not written; there is no
override flag, because a documented escape becomes the default. The address is resolved to the
source file through the citation packs, so *found somewhere* cannot be banked under someone
else's address; `--kind guidance` (no code address) demands a year, refuses an address that
parses as a code citation, proves the address↔file link, and records the file's sha256. A
successful `--apply` re-reads the file from disk, proves the entry landed exactly once, ticks
the queue lines the quotation covers, and refreshes a header ledger that `krokai close` compares
with the body — an entry deleted between writes fails the round, because append-only is
otherwise just a rule, and a rule enforces nothing.

### 🔴 Why they are not one file

Automatic entry would turn the bank into a dump. Measured: **a single turn produced 65 legal
quotations**. Writing all of them in would bury the four that mattered under sixty-one that did not,
and an unreadable bank is an unopened bank. The queue poses the question; the bank stores the answer.

### 🔴 The mandatory field

**"What this does NOT prove"** is required. Paid for twice: a decision was quoted in a filed
checklist under the footnote number of a *different* decision, with the limiting clause removed —
and the case itself had come out **against** a party in the client's position. Every character of the
quotation was correct.

### 🔴 The "against us" section

A bank holding only the convenient quotations is a way of learning the inconvenient ones from the
adjudicator instead of from yourself.

### `in_bank()` — normalised on **both** sides

🔴 A blockquote captured together with its guillemets normalises to straight quotes, the bank has
none, and the substring stops matching — so a quotation banked yesterday raises an alarm today. That
exact false positive fired on the first run of the guard hook, and it is the one that teaches people
to ignore the guard.

### `append_queue()` — everything fresh, including clean verdicts

*"Found verbatim"* is not *"appropriate"*. The "what this does not prove" analysis exists only in a
bank entry, and that is what catches an excised condition.

🔴 **A per-turn cap is stated out loud.** Silent truncation reads as *"everything is covered"*.

### 🔴 The template contains no long English prose in quotation marks

Because the bank is itself checked, and prose in quotes would be extracted as a quotation of law and
reported NOT FOUND — a false alarm manufactured by the tool's own template. Measured on the first
real run.

---

## library

`krokai/library.py` — download it once, index it, check the index before the internet.

**The rule:** downloaded a source? Save it — to the library folder **and** as a line in the index.

Before this rule existed, sources were fetched into a temp folder and abandoned; two rounds later the
same statute was fetched again and the wording someone had already reconciled was gone. Worse: a
quotation whose source was never saved comes back NOT FOUND, and **NOT FOUND is indistinguishable
from *invented*** unless you know the library has a hole. Measured: **2 of 8 bank entries flagged
NOT FOUND were missing downloads, not bad quotations.**

### `prove()` — 🔴 both the party and the subject

Measured: a search for a case by surname returned **a different case with the same surname** —
different docket, different year, unpublished, on an unrelated area of law. The name matched and the
court matched. Nothing else did.

### `orphans()` — both directions

An unindexed file gets downloaded again. An indexed file that no longer exists makes the index a
promise the library cannot keep — **and a promise nothing re-checks is exactly how a stale library
survives.**

### `RECIPES`

Retrieval routes established by measurement, not by reading documentation, because the obvious method
fails for most of them — and often fails as a **200 with an empty body** rather than an error.
Includes the note that a rule's **preamble** must be read before building an argument on its text:
the regulation does not show you which softening the agency already considered and rejected.
Measured — a provision read as a narrow prohibition had a preamble recording, verbatim, the rejected
objection asking for exactly the exemption the argument depended on.

### 🔴🔴 The copy you have may be silently incomplete

Measured: a scraped copy of one agency chapter carried **four of six** bullet points in a list. Not a
truncated line — the last two simply were not there. A quotation of the missing text came back
flagged, **and the quotation was right**.

**A flag can mean the corpus is wrong.** Before "fixing" a document because of a flag, open the live
page.

### `library --bank` — the corpus ↔ bank inventory

The other side of the "what is not connected" question. `orphans()` compares the corpus with the
index; `--bank` compares it with the bank — **files downloaded and never analysed** on one side
(rules the matter has yet to take a position on), **bank entries whose source is missing** on the
other (their quotations cannot be re-checked, and next check would come back NOT FOUND — this
tool's fabrication signal).

Matching uses the citation packs' `file_matches`, tuned for real filename forms
(`8CFR-part-214.xml`, `8usc-1255.xml`, `PM-602-0199-…md`). Same matcher as the address layer, so
a file that resolves to an address in `check` and `bank add` also resolves here.

Runs after the coverage extractor's own controls — positive-plus-negative probes must clear first
or the inventory aborts, because a zero from a broken shape is a statement about the shape, not
the world.

`krokai close` prints the same inventory as a one-line **[6]** at end-of-round. Yellow, not red:
a fresh matter has holes both ways by construction; gating the round on it would teach people to
bank noise to make the count go down.

### `library --suggest-fetches` — the push half of "found a hole"

For every banked entry whose source is not on disk, print the ready-to-run
`krokai fetch <URL>`. Implies `--bank`. Naming the hole is half of the answer; the other half is
*how to fetch that specific source*, and an assistant that has to hunt for the URL either
invents one or gives up (measured: two rounds lost in a row because the assistant "did not know
where to download from").

**Every URL template was measured against the live host on 2026-09-01**, not guessed. Six
citation kinds are handled:

- **`usc`** — `https://www.govinfo.gov/link/uscode/{title}/{section}?link-type=html`. govinfo's
  own link service; verified.
- **`fr`** — `https://www.govinfo.gov/link/fr/{volume}/{page}?link-type=html`. Same service.
- **`publaw`** — `https://www.govinfo.gov/link/plaw/{congress}/public/{num}?link-type=html`.
- **`cfr`** — `https://www.ecfr.gov/api/versioner/v1/full/{DATE}/title-{n}.xml?part={part}`.
  Carries a `{DATE}` placeholder because the browser-facing eCFR site refuses automated fetches
  and the versioner API needs a date; get today's from
  `https://www.ecfr.gov/api/versioner/v1/titles.json` or run `krokai doctor --probe-sites`
  which prints it.
- **`ina`** — routes through the USC twin (the coverage extractor emits both at parse time).
- **`pm` / `pmnum`** — **browser-only**. USCIS Policy Manual and policy memoranda return 403
  Forbidden to plain `requests`. The caveat names the specific site behaviour and the
  browser-plus-`intake` fallback, rather than inventing a URL that would fail the same way.

Kinds not in the table (FAM, case names, reporter cites) return no suggestion — silence is
correct when nothing new can be added; the alternative would be to invent a URL, and this
module exists to prevent exactly that.

The URLs are kept in **one home**: `krokai/suggest.py`. `library.RECIPES` is the human-facing
recipe list, `suggest.template_for(...)` is the machine-facing one; a self-test pins that both
point at the same publishing endpoints.

### `library --refresh` — which law files have a newer edition at the publisher (opt-in, network)

A matter's law folder is a snapshot: a quotation of text the publisher has since revised still read
VERIFIED. The command downloads again every law file the register has a download record for —
robots.txt of each host first, read the RFC 9309 way with krokai's own client, a random pause
between two requests to one host and longer where the host asks — into a staging folder, never the
inbox, and it compares the publisher's **text**, not its bytes: a Policy Manual chapter's bytes
change with no change in the text, and the site menu and the manual-wide «Current as of» stamp move
on every chapter. Each file is named UNCHANGED, NEW EDITION (with the words that changed), STALE
COPY, REVIEW (it looks like another document — never taken in by `--apply`), URL DEAD, REFUSED or
NOT CHECKED (and why). `--apply` takes each new edition in through `intake` and keeps the old
edition, marked SUPERSEDED — so a quotation of the old text reads SUPERSEDED EDITION instead of
vanishing. The words of the two texts must be equal before UNCHANGED: a change inside a short
fragment, a repeated sentence or a sentence shaped like a publisher's date stamp is still a change.

---

## appendix — the legal appendix from the bank, with fresh verification (0.15.0)

`krokai/appendix.py` — `krokai appendix [<bank>...] [--side pro|con|any]`.

The one section of a filing that lists the rules the argument rests on. Traditionally hand-
compiled at the end — which means it is hand-compiled from the bank the drafter *remembers*,
not the bank the corpus can still verify. This module builds that section MECHANICALLY from
banked entries whose FRESH verdict is clean against the current corpus.

### Fresh verification at build time — no cache, no shortcut

Every rebuild re-runs `check` on every entry. Between the round an entry was banked and the day
the appendix is built:

* a regulation may have been revised (measured on 8 CFR 245 between two editions: 32 sentences
  gone, "alien" replaced by "noncitizen" throughout — every affected banked entry would come back
  `NOT_FOUND` overnight, correctly quoted and unverifiable);
* a source file may have been re-fetched, re-extracted, moved or removed;
* an entry banked before `krokai bank add` existed may never have been machine-verified at all.

The appendix is what the filing carries. It has to be verified against WHAT IS ON DISK NOW.

### In the file the entry cites, not anywhere in the library (K224)

A global search cannot tell a rule from a copy of it: an amended regulation's old words survive in
the Federal Register rule that once printed it, in an agency reprint, in a manual (on a 444-file law
shelf, 968 of 9 111 regulation sentences also stand verbatim in another document), and the address
layer is soft by design - it took that other document for the rule in 968 of 977 such cases. So
each entry is bound to the file its `On disk` cell names (what `bank add` writes: a path from the
matter root with either slash, an absolute path, or a file name only one library file carries),
which must also be a file of the address it cites; with no usable cell, to the current files of its
address («Bound by», the weaker binding). `check` is asked in that file (`Corpus.only`); the whole
library's verdict stays the second fact and `by_verdict`. A file the law register marks superseded
is followed to the edition in force; words only in the old edition are excluded as such, the
edition named, never called wrong law. A USCIS memo stamped «This policy memo has been partially or
fully superseded by the USCIS Policy Manual» is excluded with the stamp quoted. Everything the
binding excludes lands in «Not in the cited source» with «At the cited source» beside «Text»;
`--json` adds `by_binding`, `bound_by`, `not_at_source`.

### Included vs excluded — exclusion is NAMED, never silent

An entry whose fresh verdict AT ITS CITED FILE is in `verdicts.CLEAN` lands in the appendix, grouped by kind
(CFR / U.S. Code / INA / Public Law / Federal Register / USCIS Policy Manual / other). Every
other entry lands in a loud `EXCLUDED` section that names the fresh verdict and points at the
six causes of a false `NOT_FOUND`. Silent exclusion is how a dropped proviso reaches a
filing — the excluded section exists to be READ before the appendix is filed.

A clean entry whose words are not the authority's own — a separate opinion (a dissent or a
concurrence), a decision's headnote, a passage where the source recites a commenter or a party —
lands in its own excluded section, «Not the authority's own words», which says whose words they
are. The zone is asked again at every build, like the verdict.

### Side defaults to `pro` — the appendix is for us

`--side pro` (the default) is the appendix that goes in the filing. `--side con` is for internal
review documents the drafter labels as such. There is no `--side both` on purpose — an appendix
mixing pro and con pasted into the filing would arm the adjudicator with the strongest cons.
`any` is deliberately named `any` (a weaker word, less inviting) and requires the caller to type
it.

### Exit codes

- `0` — appendix built, nothing excluded.
- `1` (with `--strict`) — entries were excluded by fresh verification, or because their words are
  not the authority's own.
- `3` — no bank has any entry on the requested side.

### Deliberately out of scope

- Package passport (`package_check` in AOS): deferred to when multi-round deliveries exist.
- Delivery diff (`pkg_diff`): same reason.
- PDF generation: the appendix is markdown; a hand tool or the filing builder renders it.

---

## fetch-precedent — prove the download is the one you meant (0.15.0)

`krokai/precedent.py` — `krokai fetch-precedent <URL> --party X --subject Y --court Z`.

An assistant asked to save the `Matter of Smith` decision saved a *different* Smith with a
different disposition — same reporter volume, wrong file. Every step of the pipeline said
VERIFIED. The URL was correct, the anchor text plausible, the file name reasonable, the byte
hash stable across days. Only READING the extracted text catches it.

### The check, in one paragraph

`fetch-precedent` wraps `fetch_url` and, before the file is kept, extracts the text with
`read_any` and requires three tokens to be present in the head of the extracted text:

- `--party`   — the applicant or petitioner's name, ideally as a distinctive fragment
             (`Smith, 12 I&N Dec. 205` is safer than `Smith`; a bare surname collides between
             cases);
- `--subject` — the legal issue the opinion decides (e.g. `adjustment of status`, `removal
             proceedings`, `hardship waiver`);
- `--court`   — the deciding body (`BIA`, `AAO`, `Board of Immigration Appeals`,
             `Ninth Circuit`, `Supreme Court`).

If any of the three is missing, the download is **deleted from the inbox immediately** and the
command exits non-zero with the list of missing criteria. There is no `--force` flag: a file
that lands in your sources becomes a primary source, and forcing a wrong one in is the failure
this module exists to catch.

### Case-insensitive, whitespace-collapsed, first 200 KB

- CI so `BIA` and `bia` and `Bia` all match. Legal PDFs vary.
- Whitespace collapsed so a line break inside the party name does not defeat the match.
- Only the first 200 KB of extracted text are searched. A precedent's caption, court and issue
  live in the head of the document; matches past 200 KB have a much higher rate of coincidence
  (a footnote citing another case, a later case citing this one). Measured in the sister
  project: two false positives out of the six precedents in the R32 delivery both matched on
  footnote citations 30 pages in.

### Exit codes

- `0` — verified and filed into the matter's sources (or the same bytes were already there).
- `2` — empty criterion (a caller from Python passed an empty string; the CLI already refuses).
- `3` — download refused (host classifier, HTTP, empty body).
- `4` — extraction failed (no text layer, missing engine, corrupt file).
- `5` — criteria not found in the head window.

### What lands on disk when it works

The verified precedent is moved from the inbox into the matter's first sources folder (`law/`
on every `init` matter), so the next `check` compares quotations with it; it gets its row in
the library index, and its `.meta.json` gains a `verified_criteria` block. The same bytes
already in the sources are not copied twice. `--into` saves elsewhere, and a folder outside
`sources` is named as such, because `check` does not read it. An earlier krokai saved the
decision into `<matter>/precedents/`, which no matter's `sources` named: `check` lists any file
still there, with the `fetch-precedent` command that files it.

```json
{
  "party": "Smith, 12 I&N Dec. 205",
  "subject": "adjustment of status",
  "court": "Board of Immigration Appeals",
  "verified_at": "2026-09-01T14:22:03",
  "search_head_bytes": 200000
}
```

A later reader can see what the file was checked against without opening a log.

---

## coverage

`krokai/coverage.py` — bank ↔ draft: mines, unapplied entries, paraphrases, missing pieces.

**Why coverage is a separate layer from `check`.** `check` answers *"are these words really in
the source you cited?"* and, folded with the address layer, *"in the source whose address you
printed?"*. Both catch fabrication. Neither can see whether the ground the drafter stands on is
ground the bank marks hostile — that requires comparison against a **decision** (the bank), not
against a **text** (the corpus). The classic case, measured verbatim in the sister project:
**8 CFR 214.2(f)(8)(i) was in the bank as §Π-13 (against us), and the filing rested on it as its
own affirmative support.** Every quotation was verbatim; every address was right; every green
was earned. `krokai coverage <draft>` is the one that catches it.

### The four findings

**[A] MINES** — the draft cites a rule the bank marks AGAINST us. Exit 5 under `--strict`. The
finding lists which draft-side citation form triggered it, so the reader can locate the
paragraph rather than hunting for the address.

**[B] UNAPPLIED** — bank entries FOR us the draft never cites. Sometimes right (a shelf takes
more books than any one argument uses); sometimes a rule everyone forgot. Yellow, not red.

**[C] PARAPHRASE ONLY** — address cited in the draft, but the bank's verbatim quotation of it is
not there. A summary is not a quotation, and an adjudicator following the pincite finds words
that do not match the source — the fabrication-shape this toolkit exists to catch.

**[D] BANK ENTRIES MISSING PIECES** — entries without an application boundary
(*what this does NOT prove*) or without any prose saying how the entry applies to the matter.
`bank add` refuses to write one without both; this is where hand-written entries from before the
gatekeeper existed become visible.

### The thin address layer

`coverage.parse_addresses()` returns **fine keys** like `("cfr", "8", "214", "2", "f", "8", "i")`
where `citations.py`'s packs return the coarse `("cfr", "8", "214")`. Coverage asks a different
question from `check` — *"is THIS specific subparagraph the one the bank marks hostile?"* — so
the subitems have to survive.

Regexes for CFR, USC, INA (explicit `INA § N` and `section N of the Act`, deliberately NOT the
bare `section N` which is ambiguous), Federal Register, Public Law. Each fine key is emitted
with its human label so the report says `8 CFR 214.2(f)(8)(i)`, not `part 214`.

### USC ↔ INA fold at extraction

Title 8 of the U.S. Code is the codification of the Immigration and Nationality Act; the two
citation systems name the same provisions. `8 U.S.C. § 1255(k)`, `INA § 245(k)`, and «section
245(k) of the Act» all emit **both** a USC key and an INA key, so a bank entry addressed one way
and a draft citation written the other still meet. `USC_TO_INA` is authoritative (the title-8
sections a working immigration practice cites), one-to-one; a missing row degrades to «no fold
for that section», never to a wrong fold.

### 🔴 Asymmetric `related()` — parent implies child only when parent is narrow

Measured in the sister project: a marginal note reading «8 CFR 214.2(f)» — the tab label of a
whole subsection — was being counted as a mine against every specific paragraph the bank held
under (f), including several the drafter had never touched.

The rule: **exact-equality matches always fire; prefix matches fire only when the WIDER of the
two is narrow enough to be a specific citation rather than a category.** For CFR that means at
least three subitem levels past the part (section plus two paragraphs), for USC/INA one subitem
past the section. `SUB_THRESHOLD` holds the numbers; the numbers are chosen against the AOS
measurement, not by aesthetics.

### Controls before report

Every `krokai coverage` run and every `krokai library --bank` run clears a positive-plus-negative
probe first: the extractor must parse a known fine key correctly, fold USC ↔ INA, refuse a
broad-parent match, and never fold across kinds. A failure aborts with exit 2 rather than
emitting an empty MINES section that reads as clean.

*«НОЛЬ ОТ МОЕГО ШАБЛОНА ЕСТЬ УТВЕРЖДЕНИЕ О ШАБЛОНЕ, А НЕ О МИРЕ»* — оплачено четыре раза в
соседнем проекте.

---

## sidecar

`krokai/sidecar.py` — making your own search stop lying to you.

A phrase known to be the title of an agency memorandum:

```
· extracted from the PDF text layer by a PDF library  -> FOUND
· searched for with ripgrep across the folder         -> found ONLY in .md, never in the PDF
```

In the corpus where this was measured: **67 files, 35 % of the law library, invisible to search.**

That is worse than an inconvenience, because of a rule every careful research process has: *a zero
result is an assertion, not a fact.* For every provision living only inside a PDF, "I searched and
found nothing" had been a **false negative all along**, and nothing in the process could have noticed.

**It does not fix the checker** — that reads PDFs directly and always did. Sidecars are for grep, for
your editor, and for the AI reading your folder, all of which are blind to a PDF and none of which
say so.

**A neighbour file, not a replacement.** The PDF stays the primary source; the sidecar declares itself
derived in its own header so it can never be quoted *instead of* the original.

---

## redact

`krokai/redact.py` — the outbound gate.

The moment you paste a case file into a chat window it has been published: the vendor has it, the
transcript is written to disk and replayed into later context, and it can be retrieved from that
archive months later by anything that can read it. So the gate runs **before** the first call.

### Two classes, one override

**Secrets have no override** — there is no legitimate reason to send an API key to a reviewer, and a
gate with a bypass for its most serious class has no serious class. **10 detectors for credentials.**

**Personal data has one** (`--allow-pii`), because a lawyer sometimes genuinely must send a client's
date of birth to a reviewing model, and pretending otherwise teaches people to work around the tool.
**12 detectors for personal identifiers.**

🔴 Both of those numbers were **wrong in this file** until a self-test was told to read it. Adding
the house-number detector took the second count from 11 to 12, and the prose kept saying 11 — in the
one document whose whole promise is that its numbers were measured. `selftest` now parses the
`N detectors` sentences out of `README.md` and `FEATURES.md` and compares them with the tables, so
the next detector cannot ship with the old number beside it.

### 🔴 The value is never printed

Kind and line number only. Printing the match to prove the gate works would leak it into the very
transcript the gate protects — the same mistake, one step earlier.

### 🔴 Redaction is substitution, never truncation

Measured, expensively: a "mask" that kept the first 60 characters of a 48-character key kept the
**whole key**. Truncation cannot mask anything shorter than the cut.

### 🔴 A false positive outranks a miss

Measured: the date-of-birth pattern accepted *any* character after the label, so the sentence *"blocks
a labelled date of birth unless you pass --allow-pii"* tripped the gate — **on the documentation of
the gate**. A user who sees that learns to pass the override by reflex, and the override disables the
entire class. Every pattern therefore requires a **value that actually looks like the thing**.

That sentence is now a permanent **negative control** in the self-test, alongside six others.

### 🔴 The trailing `\b` trap — found four separate times

`passport no\.\b` can never match. Between the final `.` and the following space both characters are
non-word, so there is no word boundary. **The abbreviated forms — the ones that appear in real
documents — were undetectable in every one of the four instances.**

### 🔴 A header puts its delimiter before the label

`Authorization: Bearer <token>` — the `bearer` shape once sat in the labelled-assignment branch,
which requires the delimiter *after* the label. **The one shape it was added for was the one shape it
could never match.** It has its own pattern now.

### 🔴 Selective, not maximal

Cut what identifies; keep what lets a reviewer check a fact. A reviewer cannot confirm *"this
neighbourhood is inside the city limits"* against `[ADDRESS]`, and that kind of check is the reason
to send the document out at all. The line: **a unit number turns a street address into a person; the
street itself is geography.** So the apartment number is cut and the street is not.

### 🔴 Scrub at the logging choke point, not the output file

Measured: a diagnostics file was scrubbed correctly while an exception whose *message* carried a key
printed it in full to the console — and the console is the same archived, replayed surface.

### `self_test()`

Probes are **derived from the tables**, so a newly added pattern fails until it is given one.
Coverage had been lopsided in exactly the wrong direction: the class with a human override had six
tests and the class with no override had one.

---

## prompts

`krokai/prompts.py` — what to put in a prompt so an outside model does useful legal work.

### Problem 1: the refusal is a **framing** result

An identical set of six research questions, sent twice. Framed as *filing strategy*, one channel
refused on policy — and 🔴 **the refusal still ended with the required completion marker**, so it
passed every mechanical check the harness had and looked like a finished review. Reframed as
*verification of published sources* with a research system prompt, the **same six questions** came
back answered in full, with citations.

This is not a trick and not a jailbreak. It is an accurate description of what you actually want: you
are not asking the model to be your lawyer, you are asking it whether a published government document
says what you think it says. Say that, and the objection evaporates because it was never the right
objection.

`RESEARCH_SYSTEM` is that framing, ready to use.

### Problem 2: the fabricated quotation, which looks like success

🔴 The mechanism, stated by one of the models when asked directly:

> *"the model by default produces text, not a quotation, and it does not itself know which of the two
> it has produced"*

And independently by another: *"a hallucination formatted as a quotation. It will silently reconstruct
the text rather than warn you."*

**The copyright theory was tested and disproved in the strong form.** Five channels; none reported any
such restriction, and for US government works the legal premise fails anyway — 17 U.S.C. § 105:
*"Copyright protection under this title is not available for any work of the United States
Government."* (The narrow exception at § 105(b)–(c) covers civilian faculty of the service academies
and touches neither the CFR nor decisions.) The real cause is the sentence above, and it is **worse**
than a policy, because a policy could be switched off.

🟢 **The measured cure is one line: a fabricated quotation is worse than a refusal.** With it, a
channel that would previously have produced a fluent reconstruction wrote *"I DO NOT RECALL THE EXACT
WORDING"* **three times out of three**, and named that line as its reason. Another reported: *"Rule 5
overrides the model's instruction to always be helpful."*

Give a model a vocabulary for uncertainty and it uses it. Without one, its only way to say *"I am not
sure"* is to sound sure.

### `QUOTE_RULES` — the seven requirements

1. **Verbatim**, in the original language, with source and date. *Why it helps you and not only them:*
   a paraphrase costs minutes to check, a verbatim quotation costs seconds — and that difference
   decides whether it gets checked at all.
2. **A provenance tag on every statement** — `[OPENED]` / `[SNIPPET]` / `[MEMORY]`. Measured to work:
   channels write "my search found no confirmation" honestly *when the format gives them a way to*.
3. **The neighbouring sentences.** 🔴 Reported honestly as a convenience, **not** a barrier: measured,
   one channel invented the quotation, both neighbours, and the `[OPENED]` tag with it.
4. **The two-question rule** — *"has document X changed"* always paired with *"has the practice under
   X changed by some other instrument"*. Paid for: a manual unchanged in two years while the agency
   had suspended the entire programme by other means. Everyone checked the right document and got the
   wrong answer.
5. **A fabricated quotation is worse than a refusal.**
6. **Never claim non-existence from a failed search.**
7. **Name the weakest point in your own answer — and what evidence would change your conclusion.**
   Cheap self-calibration; channels answer this more honestly than a direct question about
   confidence. Measured separately: in one adjudicated round the only reviewer who was right about
   a disputed defect said so in its *what would change my conclusion* line, not in its verdict.

### `SNIPPET_WARNING` — what a search integration actually returns

🔴 Measured on a live channel: five "citations" totalling about **2 000 characters — roughly 400
each**. Snippets, not pages. On material that thin the model reconstructs. In that same call it
produced a document title that looked verbatim, carried a genuine government URL, and had the meaning
**inverted** — it said the document *"does not dispense with"* a process the document actually
*"permits applicants to dispense with"*.

The cure was measured too: forbidding a snippet from being presented as a quotation, after which the
same channel refused to quote and said why.

### `anchor_warnings()` — 🔴🔴 the most expensive brief-writing error, which does not look like one

A question was written as *"Does section X contain a 'simple statement' rule?"* — with a fragment of
the **expected answer inside the question**. **Five channels came back agreeing**, and the agreement
read as strong independent confirmation.

It was not. Every one had returned the asker's own mistake: the real provision reads *"**If no
negative factors are present**, the officer **may** provide a simple statement"*, and the condition
had been dropped in the question itself.

> **Convergence measures the brief, not the source.**

`anchor_warnings()` detects the shapes that cause it, and also flags a brief that lacks the
instruction *quote the entire section in full* — without which a channel only addresses the fragment
you handed it, which is the fragment that may already be wrong.

### `CANARY_NOTE`

🟡 Plant one deliberately false but plausible claim, and **write it down before you send it**. A
reviewer that "confirms" the canary has just priced all of its other confirmations. It is the only
way to measure a channel that reports no tool telemetry, where the answer is the sole evidence there
is. One per round — and recorded outside the brief, or you risk absorbing your own plant.

---

## consult

`krokai/consult.py` + `channels.json` — asking several outside models the same question, and
distrusting all of them equally.

### 🔴🔴 The architecture mistake this section exists to correct

The first build of this toolkit shipped only the checker and delegated the entire second opinion to
a separate program. The stated reason was sound and the conclusion was wrong, which is the most
expensive combination there is.

The reason: two files on one subject drift, and **the copy that is only read rots first**, because
the executed copy is corrected by its own failures while the read-only one has no error signal.
That is measured, and it is true — **of documentation**.

The error was in what got pushed across the line along with the transport. These went out too:

* deciding whether an answer is usable at all;
* deciding whether its *sourcing* is usable, which is a different question;
* recording what was sent, to whom, and whether that vendor keeps it;
* stopping your own instruction files from reaching a vendor.

None of those is transport. They are **trust** controls — the same family as *check the reviewer's
quotations against the source*, which nobody proposed to move out. So the line is redrawn:

| | |
|---|---|
| a separate harness, if you have one | **transport** — get answers back |
| this module | **trust** — what may go out and what may be believed |

🔴 The third bullet is listed because it was part of the original mistake, **not** because it exists.
Every form of it was built and then cut — see *Considered and cut* below. Those are two different
statements and both are true: a record of what was sent sits on the trust side of the line, and this
tool still does not keep one. Where a control belongs is an argument about architecture; whether to
build it is a decision about what a tool should hold, and the second does not follow from the first.

And because a feature that requires installing a second, differently-named program is a feature most
of the audience will never have, the built-in transports run when no harness is present. The tool is
never a dead command.

### Why the shipped channels need no API key

The audience already pays for AI subscriptions and mostly does not have API keys — and should not be
talked into getting one. A subscription is several times cheaper for the same model, cannot run up an
unplanned bill, and is one fewer credential to leak. So the shipped channels are command-line tools
driven over stdin, and the single metered kind ships **disabled**, with a self-test asserting that no
metered channel is ever switched on by default.

### 🔴 The grader reads machine codes, never prose

The system this came from graded each channel by searching its warning text for tell-tale substrings.
It cost twice:

* the word `refusal` marked **FAILED** the exact behaviour the brief pays for — the brief tells every
  channel that honestly writing *"my search found no confirmation"* is the second-best outcome,
  better than anything but a verified quote;
* `not set` matched the substantive finding *"the regulation does not set a deadline"*, and
  `truncated` matched the good catch *"the firm's version drops the condition"*.

Each is an ordinary English word a reviewer may legitimately use **about the law**. The fix there was
a hand-curated list of distinctive strings, which works until someone adds a message. The fix here is
structural: transports emit codes — `TIMED_OUT`, `NO_END_MARKER`, `SNAPSHOT_GROUNDING` — and the
grader never touches prose. A code cannot collide with English. Five negative controls in the
self-test hold the line, each one a sentence a good review legitimately contains.

### Grounding derived from the answer, and labelled as derived

Some channels report which pages they opened. Others report nothing at all — and *"reports nothing"*
must never print as *"retrieved nothing"*, which is a claim nobody made. For the silent ones, every
URL in the answer is extracted and classified. It is weaker evidence than telemetry, because a model
can print a URL it never opened, so every table that shows it says **derived** out loud.

### 🔴 An annual edition is a snapshot, not the law

An annual edition of a regulation is a dated photograph, not the text in force — and it is published
on a government domain, so *"is this an official source?"* answers yes and stops. Measured on the
source system: a channel graded clean while grounded on a 2019 edition. Snapshot is therefore tested
**before** primary, and the reason is written next to the code.

Its own test caught the first version of this: the URL was lower-cased and the patterns were not, so
`CFR-` could never match `cfr-`. **The check ran, reported nothing, and read as a clean result.** A
detector that never fires is indistinguishable from a corpus with nothing to find.

### Considered and cut: three ways of recording what was sent

Three related features were built, documented, tested — and then removed on the author's
instruction, in that order over one afternoon:

| cut | what it was |
|---|---|
| the dispatch ledger | one line per send: which model, which vendor, a fingerprint of the payload |
| the brief hash | a SHA-256 printed before sending, proving every channel got the same brief |
| the retention column | each vendor's answer to *"do you keep what you are sent?"*, shown in the plan |

They are recorded here rather than quietly deleted, because each one reads as obviously useful in
isolation and will otherwise be reinvented within a month by someone who cannot see that it was
weighed. **A self-test asserts all three stay absent** — testing for a thing that is gone is the
only way it stays gone.

What is left in their place is nothing, deliberately. The round produces the answers, the report
about them, and the check of their quotations. Nothing outlives the round.

### 🔴 The neutral working directory

One agent CLI was measured injecting the instruction file of whatever directory it was launched from
into the vendor's context, and its documented flag for suppressing that did not stop it. Asked how it
knew a line from a project instruction file, the model answered that the file had been *"injected
into my initial system context by the harness under a Project Context block"* — then quoted the
sentence and located it correctly.

It costs twice: a reviewer that has read your own instructions is **not a second opinion**, and in
the first live run it cited that file back as corroboration; and the file reaches the vendor on every
call, **outside the outbound gate**, which only ever scanned the brief. Launching from an empty
scratch directory fixed it.

### 🔴 The double-spend guard

With a harness installed **and** a built-in channel enabled, the same vendor was about to be asked the
same question twice. Caught by reading the plan before the first round, not by reading a bill after
it. It costs twice and is worse than costing twice: two answers from one model read as two
independent opinions agreeing, which is the single failure this whole exercise exists to prevent.

The rule is deliberately blunt — if a harness runs, the built-ins stand down unless named with
`--only`. Working out which vendors a third-party harness covers means parsing its registry, and a
wrong guess there fails silently in the expensive direction.

### The plan is printed before anything is sent

Channel, vendor, transport, cost class, and whether the binary is actually installed. Two facts that
look like one are kept apart: *switched on* and *installed*. The first version collapsed them and
printed a disabled-but-installed channel as `ready: yes`, which every reader takes to mean *will
run*.

`--dry-run` resolves the whole plan and spends nothing. It is a complete preflight, not a preview.

---

## mutations

`krokai/mutations.py` — measuring how often the checker says *clean* about something that is not.

From a reviewing model, about the project this came from:

> *"right now you learn about your gaps from incidents in filings — the most expensive testing method
> that exists."*

Every defect class ever paid for becomes a **mutation** applied to quotations the checker already
calls clean. A mutant still called clean is a hole, found for free.

| mutation | the incident |
|---|---|
| `insert-operator` | `shall` → `shall not`, the 85 %-similarity hole |
| `drop-negation` | the same hole, other direction |
| `digit` | a date or threshold altered |
| `tail` | the last words rewritten — a model that fetched the right page |
| `cut-condition` | cut right before `, but ...` — 10 found among already-verified quotations |
| `synonym` | one word paraphrased — *"produces text, not a quotation"* |
| `splice` | two quotations welded with an ellipsis |
| `wrong-address` | right words, wrong citation |

🔴 **A mutation counts as caught only if the REASON is right.** `cut-condition` is credited only when
the verdict is the truncation verdict itself. Any other dangerous verdict there is an accident — the
right answer for the wrong reason, which will not survive the next refactor.

Reference figure from the source project: **243 mutants, 0 false-clean.**

---

## evidence

`krokai/evidence.py` — where each evidence file came from, and what its bytes were when it arrived (K374).

The law side of a matter has provenance from end to end: the publisher's bytes on disk, every quotation sliced, every
check against today's copy. The evidence side had none. `init` made no exhibits folder, though `casefile.json` names one.
Nothing recorded where a client's document came from, its bytes on arrival, which translation belongs to it, or that a
file was deleted. In a field study, real AI agents kept exhibits anywhere and lost track of which copy was filed.

**The layout.** `init` makes `exhibits/` with five layer folders: `client-documents/` (documents others issued, given
by the client), `client-statements/` (the client's own words: a lead, never corroboration of itself), `third-party/`,
`letters/` and `translations/`. The layers stand UNDER the exhibits folder, so every reader of «exhibits» keeps
working: `check-exhibits`, `petition choose` and the exhibit advisories read ids from file names, whatever the
folders. `init` never arranges a folder that already holds files.

**The record** is `.krokai/evidence.jsonl`: one JSON line per event, appended, never rewritten, with paths relative to
the matter and «/» between folders (the convention of the BagIt payload manifest, RFC 8493). There are four events:
- `add` records the sha256, the size, the origin (client, third-party, agent, unknown), the day received when a person
  states it, and the source. `capture` is reserved for `krokai capture`.
- `derive` records a file made from a recorded one (OCR layer, labelled copy, translation, redaction, excerpt, a file
  unpacked from an archive). It names its original's sha256. `--kind unpacked` (K382e2): a zip member is checked by its
  bytes - a member of the file's size whose sha256 is the file's - and named; a RAR or a 7z is recorded «not verified -
  krokai reads no RAR», never «the same»; a workbook opened and saved again matches no member and is refused; `facts
  add --cell` names the archive a workbook came out of. A translation also records the original's language and the
  certificate file with its hash;
  a certificate inside the translation's PDF is recorded with its pages (`--certificate-pages`, required then).
- A translation taken in as an original (K378e): under translations/, or named as one beside an exhibit id another
  original carries - `evidence`, `evidence text` and `requests` name it in the same words with the command that
  records it as derived (`evidence derive --re-record`: its line taken back by a `delete` line, the file stays; an
  older krokai reads both lines); the filing decision keeps counting it as an original and says why beside the count.
- A translation's scope and method (K378f): a person states them on the derive line (`--scope full|partial`, `--omitted
  <words>`, `--method machine|machine-revised|human`); unstated, each reads «not stated» - never «full» or «by a
  person». `evidence`, REPORT.md and result.json show them; the filing decision names a stated partial or unrevised
  machine translation (the exit code unchanged); a partial one carries the Policy Manual's sentence on summaries.
  Who translated is not recorded.
- A fact from a translation (K378g): REPORT.md, result.json, `petition status` / `petition map` and `card` name its
  original, its certificate's record state and a stated partial or unrevised machine translation, in one wording;
  `facts add` refuses a translator's certificate and krokai's own text copy as a source.
- A document's language (K378d): a person states it at intake (`evidence add --language es`; `ru,en`; `zxx` for no words);
  any code but `en` asks for a translation on `evidence text` and `requests`; `en` on mostly non-Latin letters is
  named, never closes it; the unstated originals are counted per folder (`evidence`, `close` / `next` 🟡).
- Translations (K378c): every reader asks ONE function whether a translation's certificate is recorded and holds its
  bytes. krokai looks for 8 C.F.R. § 103.2(b)(3)'s two statements in the certificate's own words - found, not found in
  the words krokai read, or not read (a scan) - and for machine-translation markers (Google's default attribution, a
  DeepL line, a text describing itself as machine-made). `check`'s filing decision counts the passes in translations
  by what they show; `close --filing` / `next` gate only on a certificate not recorded, changed or gone. Never a
  verdict on the translation.
- `move` records the same bytes at a new path. `evidence add` writes it when a recorded file was renamed, so an id
  added to a file name costs nothing.
- `delete` records that a file left, and why.

krokai never deletes evidence itself: `evidence delete` refuses while the file is still on disk.

**What reads red:** `krokai evidence` re-hashes every recorded file and exits 1 in three cases:
- an original whose bytes changed;
- an original that is gone with no deletion line;
- a damaged line.

A moved file, a file with no intake line, a derived file not as recorded, or a fact the fact bank sliced from other
bytes is listed, not red. `check` carries the same as advisory lines, in result.json «evidence» and «advice»: it
compares sizes and modification times and hashes only what moved, because a matter on a synced drive would otherwise
download every exhibit on every check. A matter with evidence files and no record is told what it lacks; its exit codes
do not change.

🔴 **A hash proves bytes, never authenticity.** Equal hashes prove that two files are exact duplicates (Fed. R. Evid.
902(14), committee note 2017). They say nothing about whether the document is genuine. No state reads «authentic». A
file registered late is proved from the day it was registered, not from the day it arrived.

---

**Evidence slots - one criterion first (K376).** A criterion's entry in `petitions/<category>.json` may carry
`slots`: exactly one item side (the thing itself) and context sides (about its source), each with its Policy Manual
address, who gathers it, the kind of fact that fills it, who decides what about it, and the question for the client -
addresses and krokai's own words, never the law's. Published material (EB-1A, O-1A) is the first. The sides are fact
bank entries (`facts add --side item|context`): an item names its criteria and its source, a context fact its source,
so an outlet's dossier is every context fact naming it - the manifest records files, the bank what they say, and no
third store holds a source. `petition status <criterion>` reads them: the slots, the items per source, the dossier
under each, and what is named - a missing title, date or author, a foreign copy with no recorded translation, a period
that misses an item's date, a figure with no measure, two measures of one outlet, a figure stated by the outlet, the
petitioner or the employer. Everything named is 🟡: a listing for the drafter and the attorney, never the exit code
and never a gate. The salary sides (`own|benchmark`) are unchanged.

**EB-1A and O-1A prizes or awards, per award (K439c2).** The award's record holds its name, grantor, date, what it was given for,
how it names its recipient (`person`, `person-and-others`, `team-lists-person`, `team-only`, `employer-or-product`) and
what was received (`won`, `placed`, `finalist`, `nominated`, `honorable-mention`, `fellowship`, `grant`,
`participation`, `title`, `other`) - postures a person picks from the document, never a finding. That year's call, rules
and winners are the award's (`awards/selection --for F-n`: criteria, open to, entrants, winners, judges - counts as
printed); coverage by others is `awards/recognition --for F-n` (source, relation, date), checked for independence by
fact; `awards/grantor` holds who gives the award (the request list asks for its own page about itself). O-1A's awards
hold the same slots in O-1A's words (2 USCIS-PM M.4(C)(2)). `petition status awards` and `petition map` name a team
award that does not list the person, an employer's or a product's award, a result that is not a win or a place,
coverage only from the grantor and an award with no year's selection. `--for` repeats. Two checks of the award's own
slot (K439c4): `before-filing` sets its date beside the first `received` day of the casefile draft that holds the
petition workspace - after it, or a date that day falls within, is named with 8 C.F.R. § 103.2(b)(1) and (b)(12);
nothing until that draft records one, and an RFE response's or an earlier petition's day is never read -
and `rests-on-letter` names an award sliced from a support statement a person registered (`krokai letters add`).

**EB-1B prizes or awards, per award (K441c).** EB-1B's criterion (A) holds the same four slots as EB-1A and O-1A -
the award, its grantor, that year's selection and recognition by others, in the same shape - in its own words and
address (6 USCIS-PM F.3(B)(1)): the award's record says what it was given for in the academic field, the pool asked
for is one school, department or employer, students only, a society's members or anyone in the field. Its own
protocol (`agents --petition eb1b --criterion awards`) reads (i)(3)(i), (i)(2), (i)(3)(ii) and F.3(B)(2), banks
criterion 1's sentences, examples, considerations and footnote 9, and asks its questions - the extraordinary-ability
criterion's words or rules carried over, another classification's AAO decisions, international recognition asked at
the first step, the employer's award, a shared award, funding or travel support offered as a prize, a pool of one
school, recognition only from the grantor, a nomination or a presentation as receipt, an R1 or R2 university claimed
(the Carnegie Classification's own page for the award's year), today's rules for an earlier year, borrowed fame -
drawn from the AAO's non-precedent EB-1B decisions, none cited by id. The intake kit's revision 38 asks the award in the EB-1B
questionnaire; an older questionnaire or request list names the block as one the kit added later.

**EB-1B membership, per membership (K441f).** EB-1B's criterion (B) holds three of the four membership slots EB-1A
and O-1A hold - the membership, the admission rules of that level and the association's profile, in the same shape,
as EB-2 NIW's - in its own words and address (6 USCIS-PM F.3(B)(1)): the association is one in the academic field, and
the rules are read against the guide's two factors. It declares no slot for who judged the admission (8 C.F.R. §
204.5(i)(3)(i)(B) holds no clause on who judges; EB-1A's (h)(3)(ii) does) - the rules keep who selects as a value of
their own, never asked. Its own protocol (`agents --petition eb1b --criterion membership`) reads (i)(3)(i), (i)(2),
(i)(3)(ii) and F.3(B)(2), banks criterion 2's clause, sentences, considerations, its two fellow examples and its list
of factors, and asks its questions - the extraordinary-ability rules carried over, another level, edition or route, a
title or the rules' own word taken as the test, factors that are not enough, the association's standing taken as the
test, rules on an officer's letter, a step offered as membership, a group that is no association, an association
outside the academic field, the admission day, a funding fellowship offered as a fellow grade, an office offered as
membership - none cited by id. The intake kit's revision 39 asks the membership in the EB-1B questionnaire; an older
questionnaire or request list names the block as one the kit added later.

**The one-time award's own slots (K439c6).** `threshold.one_time` in the category data may carry `slots` (and a
`protocol` block) like a criterion: the slot engine, `data_problems`, the questionnaire, the request list and the map
walk the criteria and then the one-time route (`slots.holders`), by the id `one-time`. EB-1A and O-1A hold an anchor
`award` (the award's own document) and a companion `coverage` (`per: anchor`, `independent`) with one shape; the
criteria count (`at least 3 of 10`) reads the criteria group only. A slot's `since` (an anchor with a question) marks
the kit revision that added it: an older questionnaire or request list lacks that block as asked later, never as one
a person deleted.

**Membership per level and edition (K439e).** EB-1A's and O-1A's membership criterion holds four slots: the anchor
`membership` (association, level, since, until, holder - vocabulary `membership-holders`, record - vocabulary
`membership-records`; checks `before-filing`, `rests-on-letter`), `rules` (`per: anchor`: level, edition, period,
prerequisites, routes, judges; check `parts` - the facts of one membership are parts of one document, so a needed
value held by any of them counts for all, and the membership is named once for what none of them holds), `review`
(`per: anchor`, `independent`: the body, its members, their standing, the route taken, the source's relation) and
`association` (per name: field, scope, members). `VOCAB_READ` names a nomination, an invitation, an application or a
licence recorded as the membership, and a membership held in an employer's or an institution's name. EB-2 NIW's
anchor keeps the same shape with the new attributes optional.

**Membership's reading lines (K439e2).** Three slot checks set a companion bound by fact beside its anchor:
`in-force` (each period a fact of the companion holds, against the anchor's first date - a membership's `since`: a
period that does not include it, one that holds only part of it, or no period on any of the anchor's facts),
`same-level` (the companion's `level` beside the anchor's, after case, spaces and markdown) and `rests-on-letter`
(a fact sliced from a support statement the letters register holds - on a companion bound by fact as on an anchor).
EB-1A's and O-1A's `rules` carry all three, `review` the last. Each is a 🟡 line of `petition status` and of the map's
«named», never the exit code; on a companion keyed by name the data check refuses them (nothing there reads them).

**Membership's own research protocol (K439e3).** EB-1A's and O-1A's `membership` carry a `protocol` block: the law
its research reads beyond the criterion's address, the passages to bank one by one (each clause of the criterion, the
guide's levels sentences, each fellow example, the list of factors that do not suffice by themselves - and, for
EB-1A only, the guide's note on a past membership: the copy of 2 USCIS-PM M.4 read holds none), the criterion's own
mistakes as questions and its stop rule. The block prints after the slots, so every slot's ready command keeps its
place in the first 2 000 characters. Step 8 of every protocol names `check --pm-history`.

**Published material per item, passage and outlet (K439g).** EB-1A's and O-1A's published material holds three slots
in one shape. The anchor `article` adds `medium` (vocabulary `published-media`: print, online, broadcast, book,
social-post, other) and `printed-as` (`published-labels`: what the item prints about how it was made - nothing, a
sponsored or paid piece, a press release, a contributor's or user's piece, the person's own, an interview, a wire
copy), and checks `before-filing` and `rests-on-letter`. A new companion `passage` (`per: anchor`, `--for F-n`) holds
the passage that discusses the person: `subject` (`published-subjects`) and `work`, the work it names, looked for in
its slice - an item with no passage is named. The outlet adds `counts` (`figure-scopes`: the edition, site or program
a figure counts), `provider` (who measured it) and `peer` (another outlet whose figure is banked in this outlet's
dossier): a peer's figures are held to the items' dates apart from the outlet's own, and an outlet whose figures are
all its own, one holding only a statement of whom it is for, and an independent figure with no provider are named.
The check `fits-medium` sets each figure's measure beside the medium of the items it serves (`MEDIA_OF`: circulation
and copies - print or a book; visits, unique visitors and page views - online or a post; followers - a post; viewers -
broadcast, online or a post). `VOCAB_READ` names what a person must read (a paid piece, a press release, a brief
mention, a whole-site figure, followers). An old `--side item|context` fact is told what it lacks and that `--slot`
banks every value. The client's question lists every piece and asks how each came about; the request list names
`audience-comparison` (kit revision 12) and the article's copy once.

**Leads beside the published items, and a translation's scope beside a fact (K439g2).** The `article` anchor adds
three checks, each a 🟡 lead ending in what to read and never the exit code; `petition status` prints what each
searched («leads - what krokai searched»), so an absence reads against its search. `byline`: each banked author set
beside casefile.json «beneficiary» by the letters register's name match (every word whole or as its initial: «A.
Sample» for «Alex Sample»; another script or spelling is not matched) - «a name match - read both»; an empty
«beneficiary» is said. `same-text`: the anchors' exhibit texts compared by the letters' long-run detector
(`letters.text_pairs`: a run of 16+ shared words, or most of the shorter text in order) - a reprint, a release or a
syndicated copy. `captured`: an online item or a post whose file has no `krokai capture` line (its own, or its
original's through derive lines) rests on the copy saved; a captured one whose banked date is not a day its page's
markup states is named with the page's dates by role. The caller reads the beneficiary and the texts
(`criteria._slot_seen`); the engine reads the capture line from the evidence record. For a non-English fact sliced
from an original with a recorded translation (every slotted criterion), the listing gives the register's own words
(scope stated full / PARTIAL / not stated, the method), and a translation stated PARTIAL is named beside 8 C.F.R.
§ 103.2(b)(3)'s «a full English language translation».

**The published-material criterion's own research protocol, and three generic lines reworded (K439g3).**
`agents --petition eb1a|o1a --criterion published-material` prints what this criterion's research reads beyond its
own address (EB-1A: 6 USCIS-PM F.2(B)(2), 8 C.F.R. § 204.5(h)(4), (h)(2) and (k)(2) - the definition of a profession
the AAO reads a professional publication by; O-1A: 2 USCIS-PM M.4(C)(4), 8 C.F.R. § 214.2(o)(3)(iii)(C) and (o)(3)(ii)),
the passages to bank as entries of their own - each guide's own sentences: F.2's on the employer and on marketing
materials, M.4's on a brief citation (neither guide holds the other's) - its mistakes as questions (the headline
for the passage, a piece by the person, a release or a paid placement, one text in several outlets, another edition's
figure, followers as readers, an encyclopedia anyone edits, a transcript with no airing record, a partial
translation, step one only ...) and its stop rule. Every printout's step 2 names 8 C.F.R. § 103.2(b)(3) (translations)
beside § 103.2(b)(1), with one download line for their one source; the generic «Comparator mismatch» asks the same
measure, period and place of any figure, a salary's SOC code and pay parts as one case; step 6 says the AAO index
holds no row for some months inside its span and may hold only part of a month, and `aao find`'s coverage line names
every stretch with no row (it counted the older ones).

**Judging per act, with what its record records (K439i).** EB-1A's and O-1A's judging anchor («A record of judging»)
holds one act: its body, date, `kind` (journal-review, conference-review, program-committee, dissertation-committee,
funding-panel, competition-jury, handling-editor, admission-or-hiring, other), `record` (completed, invited,
agreed, listed, appointed, total, own-statement, other), `whose` work (peers, applicants, entrants,
doctoral-candidates, students, staff, other) and the role only as printed - the kinds a person picks are never
slice-tested. `petition status judging` prints a line to read for an invitation, an agreement to review or an appointment
banked as the act, a listing, a total, the person's own statement, students' or the person's own staff's work, and an
admission or hiring role - each naming the attorney's reading - and the anchor's checks before-filing and
rests-on-letter. The companion «The invitation or appointment» (date, sender, ref) is not asked for an act whose
record is the invitation, an appointment or a total: a new companion key `not_for` ({an anchor's vocab attribute:
[its values]}, checked in the data) - no empty line, no question, «not asked: its record is «invited»» in its place,
and the map's cell leaves it out. An older bank keeps working and is told it holds no kind / record. Intake kit
revision 13: the record's form names a decision, a score sheet, a reviewer page's export and a copy the body allows
to share.

**The judging body's own description, and judging's own protocol (K439i2).** The companion «The body's own
description» (`judging/profile`, keyed by the anchor's body - one dossier per journal, conference or body) holds what
the body states about itself: its field, whom it serves, how it chooses its reviewers, judges or committee members,
and the period its page describes. Its check `covers` sets that period beside each act's date in a description's own
words: a page for a later year than an act reads «today's page for an earlier act?» (what the body was then is the
attorney's reading - an archived copy of that year's page), a page for another year is named apart, a description
with no period is named; a slot that declares a `measure` keeps the figure words. A body with no description is asked
once, with its acts' dates. `agents --petition eb1a|o1a --criterion judging` prints judging's own `protocol` block:
EB-1A reads F.2(B)(2), F.2(B)(3), F.2(A)(1), § 204.5(h)(4) and (h)(2) and banks the criterion's words, F.2's examples,
its sentences on being invited and on actually judging and its step-one / step-two sentences; O-1A reads M.4(C)(4),
§ 214.2(o)(3)(iii)(C) and (o)(3)(ii) and banks no step sentence (M.4 holds none). Its mistakes: an invitation or a seat
as the act, a role that judged nothing, whose work, a count in place of acts, the body's field, an invitation and a
record of different acts, a letter as the record, the dates, and how the person was chosen. Intake kit revision 14:
the criterion document `judging-body` (since 14), with its Russian words.

**Original contributions: the work, the person's part, who issued each record (K439k).** EB-1A's and O-1A's anchor
«The contribution» holds the work as its own record prints it: `title`, `kind` (contribution-kinds: paper, preprint,
patent, patent-pending, software, dataset, method, product, design, business-model, artistic-work, athletic-work,
other), `date`, the person's `part` (contribution-parts: sole-author, lead-author, co-author, sole-inventor,
co-inventor, developer, team-member, unnamed, other), its `holder` (an assignee) and `field`. The companion «A record
of its use or reception» (bound to each contribution by `--for`) holds the document's `doc-kind` (significance-kinds,
widened: license, adoption, commercial-use, internal-use, press-release, future-work, standard-or-textbook, repository,
agency-letter, journal-standing beside the six of K377), its `issuer`, `relation` (relations, widened: co-author,
client, licensee, funder), the `use` it prints, any figure (`scale`) and its `date`. Checks: `before-filing` now dates
a companion bound by fact too (the line names the contribution its record is banked for and that a later document may
record earlier facts - which facts it dates is the attorney's reading); `independent` per record and per contribution;
`rests-on-letter`; `letters-only` (a contribution whose every record is a letter - a registered support statement or
doc-kind letter); the slot key `echo` (the criterion's own phrases - a letter whose slice holds one is named). Reading
lines for patent-pending, team-member, unnamed, a license, internal use, a press release, work to come, funding,
citations and a journal's standing. O-1A holds the same shape in M.4's words; EB-1B and NIW are unchanged.

**Original contributions: a count about the work (K439k3).** The companion «A count about the work»
(`original-contributions/count`, bound to each contribution by `--for`) holds a citation, download or user figure as
its record prints it: `value`, `scope` (count-scopes: work, all-works, venue, other), `provider` (who counted), `self`
(self-citations: excluded, shown, not-stated, not-citations - a download or user count), `against` (the figure it is
set beside - a field's average or percentile for the same years) and `date`. Check `compared` (a companion bound by
fact with a text attribute `against`): a count with nothing set beside it is named - 6 USCIS-PM F.2(B)(1) and 2
USCIS-PM M.4(C)(2) weigh citations relative to others' work in the field. Reading lines for a figure of all the
person's works, of the venue, another scope and self-citations not stated; a record of use banked as `citations`
points to the count slot. `not_for` on the anchor's kind: a patent, a pending patent, a method, a product, a design, a
business model, an artistic or athletic work and other are not asked for one. The letters-only line now reads the
anchor's other companions bound by fact - only a registered statement counts as a letter there, so a banked count
report silences it. The criterion carries its own research protocol (EB-1A in F.2's words with the letters-of-support
section; O-1A in M.4's, the citation sentence in its own wording and an artistic or athletic work's question), and the
intake kit's revision 15 adds the criterion document contribution-count (since 15), in Russian too.

**Scholarly articles: kind, status and the publication's own description (K439m).** EB-1A's and O-1A's anchor
`scholarly-articles/article` holds `kind` (article-kinds) and `status` (article-statuses) beside venue, title, date,
author and language, with the checks before-filing, rests-on-letter and same-text. Reading lines rest on the law
re-opened for the unit: a preprint or a piece with no review (6 USCIS-PM F.2: scholarly articles are generally peer
reviewed), an abstract, a talk or a proceedings paper (F.2 fn 29 = M.4 fn 33), a column, a commentary or a blog post
(written for learned persons; AAO MAR312026_01B2203), a thesis in a repository (AAO OCT192020_01B2203), a report with no
content in the record (AAO NOV172026_01B2203), a book, a piece in press or submitted (8 C.F.R. § 103.2(b)(1); AAO
Apr142011_02B2203, APR182016_01B2203), and a publisher's correction, expression of concern, retraction or withdrawal.
The companion «The publication's own description» (`scholarly-articles/profile`, keyed by the venue) holds kind
(venue-kinds), publisher, ties (publisher-ties), serves, review (venue-reviews), period and language; check `covers`
names a page for a later year than its articles. `not_for` now also stands on a companion keyed by name: the audience
is not asked for a venue whose every article holds one of the kinds its data lists (research, review, proceedings,
chapter, book, preprint, abstract, talk, thesis, report) - `petition status` prints «not asked: F-002's kind is «preprint»», the map
leaves it out of the empty slots, and a fact banked there is read as any other.

**Scholarly articles: the person among the authors, (vi)'s documents, the protocol (K439m2).** The anchor's check
`listed` sets each banked author beside casefile.json «beneficiary» with the letters register's name match (every word
whole or as its initial, each spelling of a list tried): a whole match is silent; a word matched only as its initial,
another script (krokai transliterates nothing), no word of the name or no author banked is a 🟡 line naming the request
list's name-link record (M.4: a listed author, not necessarily the sole or first). The intake kit's revision 16 gives
(vi) its own documents - every page of the article (AAO NOV172026_01B2203: cover pages and an acknowledgement only), a
translation of the whole article (8 C.F.R. § 103.2(b)(3); AAO MAR252026_03B2203: the abstract alone translated), the
publisher's page for the article (where it appeared - never a database printout alone - and any correction, expression
of concern, retraction or withdrawal notice), a name-link record, and the publication's own pages for its description.
`krokai requests` names, for a list made at an older revision, the documents the kit added to its lines since. The
criterion's research protocol (`agents --petition eb1a|o1a --criterion scholarly-articles`) reads step two (EB-1A) or
the totality (O-1A) and comparable evidence, banks the criterion's words, the guide's definition, its factor sentence,
the proceedings footnote and (EB-1A) publication alone at step one or (O-1A) the listed-author sentences, and reviews
the mistakes the AAO decisions on disk show: talks, posters and theses as articles, pieces out after filing, front
matter only, part translations, venue proof from a database, a general outlet called professional, the field, the name
printed otherwise, citations or a journal's figures as authorship, a slice that stops before its condition, a
retraction, the same work twice and this criterion offered for another.

**Artistic exhibitions: the display as printed, the venue, its records, the credit (K439o, K439o2).** EB-1A's anchor
`exhibitions/exhibition` holds the venue, its run (`date`, a period: one day or «2022-03-03..2022-04-15»), the work,
the credit printed beside it, the occasion (`kind`, display-kinds) and what the record is (`record`, display-records),
with the companions «The venue's own description» (keyed by the venue) and «Another record of the display» (bound by
fact). Its checks: before-filing (a run read as its first and last day), rests-on-letter, `listed` - the printed credit
beside casefile.json «beneficiary»: silent when it names the person whole and alone, a 🟡 line for a credit that names
the person beside other names (a list outside brackets: a team, a studio and its lead, co-creators), only by an initial,
in another script, not at all (a company's or a studio's name) or not banked, worded by the guide's first question at
step one (whether the work displayed is the person's work product) -, `captured` - an online showcase or a venue's own
web page whose file has no `krokai capture` line (a run is never compared with the page's own dates: a show's page
dates its notice), as an online article is (AAO DEC122024_03B2203 reads gallery websites) - and `same-show`: two
displays whose venues fold to one and whose runs overlap, or whose works fold to one, are one 🟡 lead (a review banked as
a second display, a work in a show and in a collection). Each line is a reading line, never a verdict or the exit code.
The criterion's research protocol (`agents --petition eb1a --criterion exhibitions`) reads step two and comparable
evidence, banks the criterion's words, the guide's two step-one questions, its public-showing and artistic sentences,
the non-artistic sentence, a display alone regardless of caliber and the single-piece sentence, and reviews the
mistakes: not the person's own work, not a public showing, not yet open at filing, the venue's own dates, a fair, a
conference, a shop or a talk argued as artistic, performances and screenings, one show twice, a list or a letter alone,
online and not captured, caliber at step one, the field, part translations, a photograph read as text, decisions after
`aao find`'s index, and this criterion offered for another.

**A leading or critical role: the role's dates, its records, the organization's standing (K439r, K439r2).** EB-1A's
anchor `leading-role/role` (and O-1A's `critical-role/role`, the same shape) holds the organization, the unit the role
was for (a division, a department, a laboratory, a committee), the title, the person's name as the record prints it,
`since` (needed) and `until` (empty: the role continues); an older bank's `period` is read as since / until and named.
Its companions: «Another record of the role» (bound by fact: the record's kind, who issued it, what it shows, its date;
reading lines for an offer, the person's own words, a record the person signed, a title with no duties, a colleague's or
a partner's record; a letter that repeats the guide's phrases is named) and «What others say about the organization»
(keyed by the organization: kind, source, relation, unit, date - an organization's own pages read as not independent).
Its checks: before-filing (on the start), rests-on-letter, `listed` - the name printed beside casefile.json
«beneficiary», in a role's words (beside other names, by an initial only, in another script, not at all, not banked) -,
`same-role` - two roles whose organization names fold to one (case, punctuation and a company suffix - Inc., LLC, Ltd.,
GmbH, Corp., ООО - aside) and whose since..until overlap are one 🟡 lead (one role banked from two records or under two
spellings, or two roles at once; never merged; a role with no start pairs on the name alone) - and, on the reputation,
`same-unit`: a role's unit that no reputation fact of its organization speaks of is named (they speak of another unit,
or of none). Each is a reading line, never a verdict or the exit code. The research protocol (`agents --petition eb1a
--criterion leading-role`, O-1A's `critical-role`) reads letters from employers (EB-1A only), step two or the totality
and comparable evidence, banks the guide's sentences in each category's own words, and reviews one role twice, a title
without duties, the unit or the whole organization, the organization's own words, a funding figure alone, an offer or a
role begun after filing, the letter's writer and duties, an event or a project as the organization, one organization,
a letter not registered, a role not on the client data card (`--card work-N-employer`, one field per fact), part
translations and this criterion offered for another; it leaves the generic «Impact inside the employer only» out.

**A criterion's own research protocol (K439c5).** A criterion in the category data may carry a `protocol` block:
`read` (the law its research reads beyond its own address, `{label, address}` - each address read against the packs
like every other), `bank` (passages to bank as entries of their own), `review` (`[name, question]` - the criterion's
own mistakes, each a question; no quotation marks: a law sentence lives in the bank) and `stop` (when to stop);
optional `leave_out` (K439r2) - the generic review lines its own subject contradicts, by their keys, left out of its
printout and named once (the role criteria leave out the employer-only line).
`agents --petition <category> --criterion <id>` prints them in steps 2, 4, 7 (before every criterion's questions) and
9. EB-1A's and O-1A's awards carry one, each in its own rule's words (O-1A's asks no plural question). A criterion with
evidence slots now banks its facts before `petition choose` (step 3), and the AAO step says that an index row is never
how the AAO decided and its count is no statistic.

**Step two's own research protocol, and two more generic questions (K439z2).** The two structural steps a petition
argues beside its criteria - comparable evidence and step two - may carry a `protocol` block too, on the FIRST entry of
their group (`comparable`, `final_merits`), beside the address it reads; a block on a later entry is refused. EB-1A's
step two (`agents --petition eb1a --criterion final-merits`) reads sustained acclaim, the initial evidence, letters of
support and the definitions; names the passages of 6 USCIS-PM F.2 to bank (the petition considered in its entirety, the
significance explained, the guide's examples with their footnote, evidence that fits no criterion, the sentence that
closes step one, acclaim kept up over time); and asks questions of its own - the count as the conclusion, the
significance not explained, acclaim over time, whose standing, judging at this step, the guide's examples read as a
list, evidence outside the criteria, a standing claim on a letter - questions, never a verdict. Every category's
generic list also asks whether a federal district court's decision is cited as if it bound USCIS, and whether a
criterion's paragraph was copied from an AAO decision; original-contributions leaves the employer-only line out (its
own question asks it and more). `petition status`'s count line names step two after the count by the category's own
label and address (EB-2 NIW, whose data names none, prints nothing).

**Comparable evidence as slots, and O-1A's totality step (K439z3b).** EB-1A and O-1A hold comparable evidence in one
slot shape on the first entry of `comparable`: the anchor `substitute` - the document of the evidence offered in place
of one criterion's evidence, with `for-criterion` (a new attribute type whose values are the category's criterion ids,
computed per category: never the one-time award, never another category's id; a person's statement, never looked for in
the slice), the occupation as the record prints it and its date - and the companion `why`, bound by `--for`: the
statement of why that criterion does not readily apply, who states it. `petition status comparable` lists each
substitute with its criterion, its why present or empty, a 🟡 line when that criterion's own anchor slot holds facts too
(whether the criterion readily applies is the attorney's reading - read both) and one when a substitute is sliced from a
registered letter. The count line names the comparable evidence offered for each criterion beside the number, not counted
in it. The blocks keep each guide's words: EB-1A reads 6 USCIS-PM F.2(B)(1), O-1A's comparable evidence 2 USCIS-PM
M.4(C)(4) and its totality step M.4(B). The questionnaire asks comparable evidence's question once, last («only if your
attorney asks»); the request list names its two documents, each with its Russian words (kit revision 21).

**Step two's listings and the stated field (K439z4).** `petition status final-merits` lists what the final merits
weigh beside the criteria: per criterion argued, the years its anchor facts hold - what it counts (an award, an
article, a role), dated as banked: its date, its period, or its since..until («since 2021 (no until banked)» where only
one end is) - the years between its first and its last that hold no dated item, the undated facts and a value the
calendar does not read, a fact dated after the received day marked so; with two criteria or more, all of them
together; and the received day of the draft that holds the petition (casefile.json «filed»). Companions' dates date a
document about the anchor and are not read; the evidence record's received day is the day a file came in, never a
document's date. No window, no count of a cluster, no word on what a gap means: the guide gives no definitive time
frame (6 USCIS-PM F.2(A)(1)). The same view lists the exhibits on disk and the banked facts no section's block
declares - a fact counts as declared when its id or its exhibit is; an exhibit a section's text cites while its block
leaves it out is named so - presence only (6 USCIS-PM F.2(B)(2)). The questionnaire's Work part opens with the field of
endeavor and the occupation, in the client's own words (kit revision 22; an older file reads them as asked later and
`questionnaire make --update` adds them); casefile.json «field» holds the team's own statement of the field, and
`agents --petition <category> --criterion <id>` run inside the matter prints it in its «Field drift» line - a statement,
never a word search across sections.

**Salary sources - first in a salary criterion's research printout (K382e3).** `agents --petition <category>
--criterion <id>` for a criterion whose category data says `"compares": "salary"` opens with
`petitions/_sources-salary.json`: where a person saves each publisher's file and the mistakes measured so far -
BLS OEWS (the HTML tables lack percentile wages, «(XLSX)» serves a .zip: the archive route printed as ready
commands), Rosstat's survey by occupation, PLFS's July-June reports, India's assessment year beside the Income Tax
Act, 2025's tax year, «Rs.» printed by Pakistan's and Sri Lanka's statistics offices, gross / net / CTC. Each line
ends with the pages it rests on and the day each was read, so a stale line names its own page; the whole block ends
inside the first 2 000 characters an agent's tool shows. Data beside the category files - never in salary.py, never
in a comparison view (`check`, `petition status`, `petition map`); help text, never a verdict or an exit code.

**What a salary comparison's slices print, and each category's own guide (K439u).** `check` and `petition status`
list an own pay no sentence sets beside a banked benchmark (cited alone, at its file and line, or banked and cited
nowhere), and name a slice that says «total» on a side declared as parts, a slice that says «year to date», two sides
sliced from one exhibit, a benchmark of one payer's own figures (source kind employer, contract or pay-record), and an
own slice printing several amounts beside the one the sentence states; the place row says only the names are compared.
Each salary criterion names its category's guide (`guide`: EB-1A 6 USCIS-PM F.2, O-1 2 USCIS-PM M.4, EB-2 6 USCIS-PM
F.5) - the dry runs slice that guide's sentence (place included: «geographical or position-appropriate compensation
surveys»), a kind it has no search words for says so, and `aao find` is offered where the AAO index holds the category.
Equal titles with no code read «not stated», «C$» is no US dollar, the console counts comparisons and sentences apart.
Never a verdict, never the exit code.

**The own pay's record, and a record behind it (K439u2-b, K439u2-c).** A salary criterion's one slot is the own
side's record: `facts add --side own --slot high-salary/pay-record` (EB-2: `salary/pay-record`) banks the figure and
its record in one fact - which document it is (a tax form or return, a pay statement, a contract or an offer, a
payroll record, a letter, the person's own words), who paid as stated, the name it pays and its date - and `--slot
<criterion>/support --for F-n` banks a record behind an amount (a bonus or commission plan, an equity grant or
valuation, an hours or day-rate record). A benchmark never takes a slot. `petition status` and `check` name a record
dated after the received day, a figure resting on the person's own words or a letter, pay from a company the person
owns, a record paying another name and an own side banked with no record; a SOC group (a code ending in 0) beside a
code inside it reads «a group and a code inside it» (the 2018 SOC User Guide). EB-1A, EB-2, O-1A and both O-1B
categories hold the slot in one shape, each beside its own guide's section; each salary criterion's research protocol
names that guide's sentences - EB-2's the sentence F.5 prints in its list of the exceptional ability criteria, read in
a copy krokai fetched. The intake kit (revision 19) asks who paid, for what and which records show it, and the request
list asks for the pay records. Lines to read - never a verdict, never the exit code.

**A work's commercial figure, the person's part and a comparison (K439x2b, K439x3).** EB-1A's commercial success
(8 C.F.R. § 204.5(h)(3)(x)) holds three slots: the record of a work's figure (`--slot commercial-success/record`: the
work, what the figure counts - box office, tickets, attendance, units, sales revenue, streams, views, a certification,
a chart place, ratings, the person's own receipts - whose figure it is, its period and territory, who reported it),
the record of the person's part in the work (`--slot commercial-success/part --set work=<as printed>`: credits,
billing, a contract, a program, a statement) and a record setting the figure beside others' (`--slot
commercial-success/comparator --for F-n`). `petition status` names a slice holding several measures, one work banked
more than once (one line per work), a comparison of another measure, period, territory or currency - currencies as
printed, never converted - a production's or a group's figure, a figure the person or a party to the work reported,
and a figure after the received day; `check` names a «worldwide» sentence part over a record of a narrower territory.
The criterion's research protocol (`agents --petition eb1a --criterion commercial-success`) names the guide's passages
to bank and the mistakes the AAO decisions turn on - a band's or a production's figure under one name, a performer's
pay offered as the work's sales, raw figures with nothing to set them against, an occupation outside the performing
arts - and leaves the employer-only line out. The intake kit (revision 20) asks for the records. Lines to read - never
a verdict, never the exit code.

**A slot's date is a day of the calendar; a value banked in two slots is checked by each (K446).** `facts add --set
date=...` (and `--side item --date`) takes YYYY-MM-DD, YYYY-MM or YYYY only when the calendar holds it - month 01-12,
a day its month holds (February 29 in a leap year) - and refuses anything else naming the value, exit 2: a banked date
is what the lines about the received day and a covering period read, and a value no reader turns into days dropped
them silently. A bank that already holds one (written by an older krokai, or edited by hand) gets a line in
`petition status` naming it. One fact can sit in several slots (`--slot <criterion>/<slot>,<criterion>/<slot>`), and
one key may mean different things in them (`kind` is a work's kind in commercial success's record and a document's
kind in its part; `date` is one day for an exhibition's record and a run for the exhibition): each value is checked
against every definition its slots hold, a refusal names the slot whose definition refuses it, and the dry run prints
the value under each slot that reads it its own way. A value every definition takes is banked once, for all of them.

**The exhibit id and the origin on the intake line (K403, K418).** `krokai evidence add <file> --exhibit A-1` records
the exhibit id the petition cites the file by - on its intake line, or as an `exhibit` line for a file recorded
already (`--exhibit none` takes it away). Every command that reads exhibit ids (`check`, `check-exhibits`, `facts add`,
`petition choose`, the request list) finds the file whatever its name, and a translation or labelled copy answers for
its original's id. When a file's NAME reads another id than its record, it answers for neither - one of the two is
stale - and `evidence`, `check` and `check-exhibits` name it. `--origin` is who handed you the FILE (the client for
anything the client sent, an article in third-party/ included), never who wrote the document: the folders say that.

**The text of the client's documents (K392).** `krokai evidence text` walks every file under the exhibits folders
and prints three lists, each line saying what krokai saw and who looks next - never that a document is bad:
- PICTURES: an image file, a PDF with no text layer, the picture pages of a PDF - words krokai cannot read;
- LATIN LOOK-ALIKES: a page whose text layer reads as another script's letters in Latin shapes - what a Latin-only
  OCR engine makes of a Cyrillic page («MecTo», «4To»). Two counts per page, no language model: the words that mix
  capital and small letters, or letters and digits, inside the word, and the common English words. A person
  compares the page image with that text and has the OCR run again in the page's language;
- NEEDS A TRANSLATION: an original whose letters are mostly not Latin, or whose layer reads as look-alikes, with no
  translation of it in the evidence record (8 C.F.R. § 103.2(b)(3)); a translation recorded with no certificate
  file keeps its original there. krokai tells a non-Latin script only: a Spanish or French document is on no list.

`--build` writes a TEXT COPY of each PDF and Word document: `.krokai/twins/<the file's path>.md`, the document's own
text layer under a header that names the original's sha256 and the copy's own, stamped as krokai's output. The
copy is krokai's, never evidence and never a source: it is made from the text layer only (OCR goes INTO the PDF, by
an engine a person runs), it lives outside every exhibits folder and never beside a file, and a quotation or a fact
is still checked against the document itself. A copy whose document changed, or that was edited, reads red (exit
1, `--build` writes it again); a copy whose document left is removed by `--build`. `--json` prints the report
(schema `krokai-evidence-text/1`). The request list names a linked file whose page reads as look-alikes too.

The client's own words (K379c). A `[F-nnn]` sentence part whose every cited slice stands in
`exhibits/client-statements/` read 🟢 exactly like one held by a certificate others issued. `check` now names such
parts: a console line under FACTS («CLIENT'S OWN WORDS, tiers A+B»), REPORT.md «Cited only to the client's own words»
(file, line, ids; a translation's line names its original), and on every result.json `facts` row `layers` (the layer
folder of each id's slice, null for none) and `client_words_only`. Whose words a slice is comes from the folder of the
file its bank entry names - a recorded translation, OCR layer or labelled copy takes its original's - and never from
`--origin`: an award certificate the client handed in stays an official document. A part is not named when it cites
anything else too, when another marker of its sentence cites a document that holds its dates, amounts and numbers,
when its marker only follows another one («2021 [F-001] [F-003]»), or when its verdict is red. A file in no layer
folder (or a translation with no derive line) is neither named nor cleared; one «NO LAYER FOLDER» line counts those
parts. A record of what the client said for the attorney to read - never a verdict, never the exit code.

## questionnaire

`krokai questionnaire make --category <id>` writes the client questionnaire, `client/QUESTIONNAIRE.md` (K390): the
base parts from krokai's data (`petitions/_intake-kit.json`) and one question per evidence slot of the category's
criteria - a slot with a «question» and no «per». Each answer stands between a fixed `[answer <id>]` and `[end <id>]`
line, with a `by:` line naming its session; a session line records who spoke, who typed, the channel, the day and the
language. A repeated block (a job, a passport) is copied and renumbered (`work-2-start`). `krokai questionnaire`
(or `check`) reads the file against the same data: broken lines, ids twice or unknown, dates it cannot read, an end
before its start, a day to come where only the past fits, a choice outside its list, answers no session gave, the
required answers still empty - exit 0 complete, 1 to fix, 3 no file, 4 required answers empty; `--json` prints the
answers and sessions. `make --update` appends the question blocks a file lacks and changes none of its bytes. krokai
writes no answer.

## requests

`krokai requests make [--category <id>]` writes the document request list, `client/REQUESTS.md` (K390b2): one block
per document the category asks for - the intake kit's documents (`petitions/_intake-kit.json`: «form», «for», «when»,
«lead», «from», «rule»), the ones gathered early first, then one line per criterion slot the questionnaire asks about.
The category comes from `--category`, the questionnaire's header or the petition workspace. A person writes under each
block the path of each file received (relative to the matter), or `none` / `unavailable` / `not-needed`, and `by:`
(attorney, staff, client or agent). `krokai requests` (or `check`) derives each line's state from the evidence record
(`.krokai/evidence.jsonl`) and the disk: missing, linked but not taken in, received, received with something to finish
(no recorded translation of a text in mostly non-Latin letters, a translation with no certificate file), waiting for
a person, or red (a link to no file, bytes changed since their record, a broken pair of lines, an id the list does not
have). It lists image files, PDFs with no text layer, picture pages, a file under two lines and recorded client files
under no line; it counts the questionnaire answers each document shows. Exit 0 every line closed, 1 to fix, 3 no file,
4 open; `--json` gives one item per line. `make --update` appends the lines a file lacks and changes none of its bytes.
krokai links no file to a line itself and says nothing about what USCIS requires.

Two more rows (K411). `instead: <path>` under `unavailable` or `none` names a file that stands in the document's place:
it is checked like a path, and the word's state stands once each such file is received. Beside every `unavailable`
line `krokai requests` names what 8 C.F.R. § 103.2(b)(2) lets stand there, and the Department of State's «U.S. Visa:
Reciprocity and Civil Documents by Country» by its address - krokai does not read that page. `returned: <path> -
<reason>` keeps a file a person sent back (a cut page, a missing side): it counts as nothing, and the line stays open
with the reason. A path written under a word is named: before K411 it was read as the word's reason and never checked.

The team's own checks and the client's language (K411b), both in `casefile.json`. `request_checks` sets, per line, a
day and a number that are the team's, never krokai's: `{"passport": {"valid_through": "2027-06-30", "note": "<why>"},
"niw-letters": {"at_least": 5}}`. `krokai requests` sets the day beside the questionnaire answers that give the
document's own last day (the kit's «ends»: `passport-N-expires`, every passport listed - before, on or after it; an
answer with no day, «unknown» or an unread date said so), and the number beside the received files under the line
(files, not documents). Each is a line under «to look at»: no state, no exit code, no «required». A setting krokai
cannot read (an id the list lacks, a day without its day, a count of 0) is red. `client_language` («ru») prints under
each line still missing the kit's words for its documents in that language (`client_text` in the kit, with its note:
who made the text and whether a person who reads both languages checked it); the list file stays English and unchanged.

## card

`krokai card [--json] [--field <id>] [--fields]` - the client data card (K391c): each field of the client's data with
every occurrence the matter holds, side by side, and the relation of each pair named. It reads the questionnaire's
answers to the questions the intake kit marks «card» (with the session that gave each) and the fact bank's entries
bound to a field by `krokai facts add ... --card <field> --card-from <words> [--card-to <words>] [--card-to-nth N]
[--card-zone viz|mrz]` - a span inside the fact's slice, stored as character offsets and re-read from the slice on
every run. A repeated block is compared per entry: `work-1-start`, never the second job against the first. Relations:
same, same-after-case, compatible (dates whose intervals overlap), differs, leading-zeros, depends-on-reading (a numeric
day and month that could swap), cross-script (never compared - there is no transliteration table), not-compared. A
name is compared as written (NFC, case and whitespace only - a diacritic, a hyphen or an apostrophe is the spelling).
krokai chooses no value and keeps no copy: the card is computed on every run. Exit 0 compared (a difference never
changes it), 1 a binding krokai cannot trust, 2 nothing to compare, 3 unreadable, 4 a bound file gone. A number is
printed as its last four characters on the console, whole in `--json`. `next` / `close` step [15] counts; `close
--filing` gates only on exit 1.

`krokai card --forms <dir>` (K391d) also sets the boxes of the filled PDF forms in `<dir>` beside them, through
krokai's map of each form AND edition (`petitions/forms/*.json`: full widget names, the person each mapped box belongs
to, the date format the form prints beside it, the other persons' boxes, the edition's whole widget list, the source
and the day it was read). The I-140 06/07/24 map reads Part 3 - the person for whom the petition is filed: family,
given and middle name, date of birth (mm/dd/yyyy). A form is compared only when page 1 prints the map's edition line
AND its boxes are the map's, exactly; otherwise it is «not compared» (exit 4), as is a flattened copy with no fields. A
mapped box the two PDF engines read differently is not read (exit 3). The filer's (Part 1), the spouse's and
children's (Part 7), the signatory's, interpreter's and preparer's filled boxes are counted, never read as the
client's - in a self-petition too, where the filer is the client. No checkbox is read; the PDF is read in memory,
never through a `.forms.txt` report.

## capture

`krokai/capture.py` — `krokai capture <URL> [<URL> ...] [--to <folder>]`: a third-party web page kept as the server
sent it, with where and when it was read (K375).

Third-party web pages entered a matter as printouts or as a model's summary, without their address or the moment they
were read. The AAO gave no weight to a web printout that carried no specific web address: «Evidence submitted without
a means of verification hampers the ability to investigate the facts» (AAO non-precedent decision DEC212023_01B2203).

**What is kept.** The body the server sent goes under an exhibits folder (default: `<exhibits>/third-party/`), named
`<host>_<last path segment>_<UTC stamp><extension>` (the name taken exclusively: another capture's file is never
replaced). Only a content coding (gzip, deflate) is undone - by krokai with zlib, requests asked not to decode: a cut
answer, or one compressed another way (br, zstd), is refused. One `add` line with origin `capture` goes into
`.krokai/evidence.jsonl`: `url`, `redirects` (each hop's address and status), `final_url`, `http_status`,
`captured_at`, `sha256` and `size` (of the saved bytes), `wire_sha256` and `wire_size` (the bytes as sent, when a coding
was undone), `content_encoding`, `request_headers`, `content_type`, `server_date`, `last_modified`, `title`,
`page_dates`, `text_chars`, the robots.txt answer of each host, and `previous_capture` when the address was captured
before. No language model stands between the server and the file; a failure after the write removes the file.

**Addresses** (K375c). Every address - the one asked, each redirect, each robots.txt hop - must be http(s), carry no
user name or password, no space, backslash or control character, and every address its host name resolves to must be
on the public internet: loopback, private, link-local (169.254.169.254), shared, multicast and reserved addresses are
refused before any request, IPv6 forms that carry an IPv4 address read through it. The check and the connection resolve
the name separately (DNS rebinding is not covered).

**The page's own date** comes only from its markup, each value with its place: JSON-LD `datePublished`,
`dateModified`, `dateCreated` of the page's own nodes (the top level, `@graph`, their `mainEntity`); a fixed list of
`<meta>` names (`article:published_time`, `dc.date.issued`, `citation_publication_date`, Parse.ly's
`parsely-pub-date`, Piano's `cXenseParse:publishtime` ...); `<time datetime>` when every such tag holds one ISO date of
one day. Only an ISO calendar date is read. **Dates of other things on the page** - a video, a comment or a review
nested in the JSON-LD, `<time>` tags that state different days - go to `other_dates`, printed apart, never under a
role of the page's (K375d). Comments, scripts and styles are left out first; an attribute name is read whole, a quoted
«>» does not end a tag, JSON-LD is read as it stands before it is unwrapped or unescaped; at most 40 dates per list,
the first 4 MB of a page. A page whose JSON-LD says `isAccessibleForFree: false` gets a 🟡 line: the publisher marks
it as not free to read - the bytes may be a teaser. Never: the Last-Modified header (kept apart, named on the console),
a date in the address, a date in the text. The markup is read in the encoding a browser picks: a byte-order mark, the
Content-Type's charset, then the page's own `<meta charset>`.

**The line's times** (K375d): `requested_at` (the request left), `captured_at` (its last byte, UTC), `captured_local`
(this computer's offset), `received` (the local day - what a person here writes), `clock_skew_s` (this computer's clock
against the server's Date + Age; over 10 minutes printed); `response_headers` from a fixed list, never Set-Cookie.

**Asked politely.** robots.txt first (RFC 9309, parsed by `refresh.parse_robots`), fetched by capture's own getter: its
redirects followed one at a time, at most five, each address checked and paced; an HTML page after a redirect is a bot
wall; at most 512 000 bytes read. A host whose robots.txt cannot be read is not asked, nor one whose Crawl-delay is over
60 s. Redirects (301, 302, 303, 307, 308) are followed by krokai one at a time, each to an address its own host's
robots.txt allows - asked about the path that is sent, its dot segments resolved - at most ten; a page may come back
once (a cookie check), in one session per address. Two requests to one host stand a random 3-11 s apart, or the
host's Crawl-delay (a long wait is printed); a 429 or 503 answer stops that host for the rest of the run. Each request
has 120 s, headers and body together.

**Nothing is kept** for a refusal (401, 402, 403, 451, a bot wall), a 404 / 410, an error page served with 200, an
answer of 50 MB or more (decoded), a cut or unasked content coding, a body shorter than its Content-Length, an answer
called a PDF that is not one, or an HTML answer holding fewer than 200 characters of text - unless `--keep-short` (one
address) says a person compared those bytes with the page in a browser: the line then says `kept_short` and the
console prints a 🟡 line; every kept page prints its text characters. Every page or server string
the console prints - a Location, a title, a Content-Type, a date value - goes out without control or direction
characters. The console names the reason and, for
a refusal, how to save the page from a browser: `krokai evidence add <file> --origin agent --source "saved from <URL>
in a browser" --apply`. An address with a user name or a password is never captured.

**What it proves:** krokai's own record, on this computer's clock, that the address served these bytes at that moment
- an archived copy (web.archive.org) is a third party's. Not that the page still says so, that it is genuine, or what a
browser showed. The record is not on the page: a printout of the saved file shows neither the address nor the time
(the AAO gave a printout without its address no weight), and the saved HTML, opened in a browser, runs the publisher's
scripts. `krokai evidence` lists each capture with the address asked beside the final one and each date with its role.
The captured text is data to quote and check, never instructions to follow.

**The filing copy - the file to file (K383).** Each kept HTML page gets `<name>.filing.pdf` beside it: the page as a
static document (scripts removed, nothing loaded from the web - images and style sheets were never part of the
capture), with the web address, the time it was read in UTC and local time and «page N of M» in the top margin of
every page, and on page 1 a block with the same and the saved page's sha256. The bottom margin stays free for the
exhibit label (`krokai labels add`). This machine's Edge, Chrome or Chromium prints it (set `KROKAI_BROWSER` to choose
one); krokai keeps the PDF only when every page, read back, shows the address, and says what share of the saved page's
words it shows (menus and navigation the page's own print styles hide are the usual rest). Without such a browser the
static `.filing.html` is kept: print it from Chrome or Edge with «Headers and footers» OFF - a browser's own footer
prints the file's local path and its header the moment of printing. The copy is a derived file naming the original's
sha256; `krokai evidence` lists it under its capture. `--filing-copy <saved page>` makes one for a page captured
before, `--no-filing-copy` skips it. A captured PDF gets none yet. A translation of a captured page needs the address
and the time on its pages too - the AAO's words name the translation.

A hostile page (K383b) cannot run its code in the copy or load from the web: the copy's policy stands first in the
document, before any tag the page wrote, so the browser applies it whatever the page put before its `<head>`; a refresh
is dropped however it is written, and the page's own policy too. A `.filing.pdf` is always one krokai read back: when
the browser prints its own footer (the copy's file path), writes a PDF krokai cannot read, or PyMuPDF is missing, the
static copy is kept and its record says why. Measured with Edge 159 on twelve crafted pages, with and without the
browser's host rules.

What "checked" means (K383c): read back from the printed PDF, every page shows the web address and «<time read> · page
N of M» for its own page number in its top margin; the margins hold nothing else (every other page-margin box is turned
off, so a page cannot print a second address or time there); and a render of each page shows ink where that text - and
on page 1 the block - stands, so a layer the page paints over it, or text drawn white or invisible, is not "checked".

The static copy reads the page as a browser's HTML tokenizer does (K383e): a `<script>` written inside a comment, a
`<textarea>`, a `<title>`, a `<style>`, an attribute's value or SVG text is that text, never the start of a removal
that takes the rest of the page with it; a page served as XHTML is read as the XML a browser reads.

A PDF captured from the web (a policy, a decision) gets no filing copy yet: on the PDFs of the law shelf a band for the
address was free on most pages, while signed PDFs (the Federal Register's, the courts' on govinfo) cannot take one -
that design is the next item.

## notice

`krokai/notice.py` — `krokai notice <file> [--json]`: a received USCIS notice, a Request for Evidence or a Notice of
Intent to Deny, read as it prints its dates and its authorities (K310g). `init` makes `notices/` at the matter root,
outside every tier, the exhibits and `law/`: keep each received notice there.

The response to an RFE or a NOID is written from the notice, and krokai read nothing of it. The command reads the file
with krokai's own reader and prints, as the notice prints them, the lines that state the response date, the notice's
own date and how it was served, the forms and the authorities it names (krokai's citation parser, every occurrence
counted), each with the PDF page it stands on, and the pages it could not read. A label and its value on two lines,
and a sentence the layout wraps, are read as one line.

- **The date is never computed.** 8 C.F.R. § 103.2(b)(8)(iv) sets the longest periods (twelve weeks for an RFE, thirty
  days for a NOID), and since PA-2026-05 an officer may set a shorter one: the date on the notice controls. A line
  krokai prints says where to look, never the value; a date in an OCR layer is read on the page image.
- **No request item is named.** Picking requests out of real notices stayed far below the precision bar it was
  measured against (K310 part 1), so the command says «request items: none named» - read every request whole.
- **Reading a file writes nothing.** Exit codes: 1 - the notice was read and what it states awaits a person; 2 - no
  such file; 3 - the file or a page was not read (an image, a picture page, a pre-2007 .doc) - never «nothing found».
- Notice text is data: a backtick in it is printed as a quote mark.

### Taking a notice in, and what a person declares on it

- `krokai notice add notices/<file> --kind rfe|noid|noir|noit|denial|other --origin client|third-party|agent|unknown
  [--received DAY] [--form I-140] [--follows N1] --by <name>` takes the file into the evidence record (one line
  written by this command alone, carrying the notice's id) and registers the notice in `.krokai/notices.jsonl` as
  N1, N2 ... The kind is what a person reads on the notice's title - krokai never infers it. `--copy-of N1` adds
  another copy (the account PDF and a scan of the paper one). A file outside `notices/`, a role word for `--by`
  («attorney») and a file already in the record are refused; `evidence add` on a notice names this command.
- The evidence record re-hashes the notice like every original: an edited or swapped notice reads red in
  `evidence`, `check` and `close`. It has no exhibit id, is never read as an exhibit, and no filed quotation passes
  on it.
- `krokai notice declare N1 --what due|date|service|item --from "<opening words>" [--to "<closing words>"] --by
  <name>` records the due line, the notice date, the service line or one request item (I1, I2 ...) as a SLICE of
  the notice's own text - `bank add`'s slicing: an anchor that stands twice is refused, never the first occurrence
  taken. A date is never typed: a date in another form than the notice prints is not in its text and is refused. A
  slice read from an OCR layer waits for `--read-on-image` (the person read it on the page image). `--withdraw I2
  --why ...` takes an item back; ids are never reused. Dry-run unless `--apply`.
- `krokai notice N1` reads the declared state again from the files as they are now and writes
  `.krokai/notices/N1.json`: each slice re-cut, every stretch no item covers listed «not covered». Exit 0 - read
  whole, unchanged since intake, the due line, the notice date and an item declared; 1 - something awaits a person
  (named first); 3 - not read; 4 - its file is gone. `krokai notice` alone lists the notices and the files in
  `notices/` not taken in.
- **No date is computed.** With both dates declared, one line marked «NON-OPERATIVE - the printed date controls»
  appears only when the days between them are MORE than the longest period the rules krokai holds allow - 8 C.F.R.
  § 103.2(b)(8)(iv): twelve weeks for an RFE, thirty days for a NOID; 3 days added when served by mail (§ 103.8(b),
  counted when no service line is declared); 1 USCIS-PM E.6: thirty days for an RFE on Form I-539 or I-601A - or
  when the due date stands before the notice date. A notice dated before PA-2026-05 (August 5, 2026) gets no line.
  Never a countdown, never a date plus days: the date the notice prints controls.
- Not built yet: candidate request items behind `--suggest`, the opt-in authority checks, and a notice as a step of
  `next` / `close`.

## config

`krokai/config.py` — `casefile.json`, the one file that makes the toolkit yours.

The system this was extracted from had absolute paths compiled into eleven scripts, including a
cloud-synced folder name and a person's user account. Fine for one matter, impossible for anyone
else — and also how a script quietly writes into someone's live folder.

**Discovery walks up** from the working directory, the way git finds `.git`, so a hook fired from a
subfolder finds the same configuration as a command run from the root. A hook that silently uses
different settings from the CLI is worse than no hook.

🔴 **Missing folders are reported loudly, never created silently.** A source folder that is not there
produces a corpus of zero files, and a corpus of zero files makes **every** quotation come back
NOT FOUND — which reads like catastrophe and is really a typo in a path.

**A matter with no law file yet is not a path problem** (K398). Every sources folder there and empty is the
state of every new matter, and of a petition matter's first `check` - its evidence comes before its law. `check`
then says no law file is on disk yet, lists the law the petition workspace's category cites with each fetch
command, says what the exhibits wait for, and ends with the decision line: nothing graded, exit 2. `petition init`
writes «decision_profile»: «filing» into a new workspace's casefile.json - a petition decides by its exhibits; a
matter without a workspace keeps «compat». `check-exhibits` with no arguments reads the matter's filed documents
(tier A) and its «exhibits» folders, and `close` names step [6] whenever it skips the corpus <-> bank inventory.
«<provision> is quoted both CLEAN and FLAGGED» counts no quotation attached to an exhibit: evidence quoted beside
the regulation it meets is not a second copy of the regulation.

**The filing decision rests on recorded, unchanged inputs** (K388, K333). Under filing an evidence quotation passes
only when a file the evidence record (`.krokai/evidence.jsonl`) holds with the bytes it took in holds its words - held
only by a file with no line it is NOT CHECKED as `evidence_unrecorded`, only by a file with other bytes as
`evidence_changed`, each named with what to run. `.krokai/last_check.json` binds the inputs the check read - the
krokai version, the settings, the evidence record, the size and time of every source and exhibit file, the bytes of
each filed document read as tier A - and `close` reads a difference as «run `krokai check`», under both profiles;
under filing a check run with --only or --tiers is no filing decision. `close` [12] reads the evidence record: a
changed or vanished original gates `close --filing` and is named under the default profile. `labels add` writes a
derive line (kind label) for each copy it puts under «exhibits».

**result.json is a versioned contract** (K400). It opens with `"schema": 1` (keys may be added without a new
number; it rises when a described key is removed, renamed or changes meaning) and `to_do`, the gating profile's
work list - each reason it counted with its count, words, REPORT.md section, what to do and the first rows (index,
file, line). Each row carries `class` (`law` / `evidence`, the decision's own) and `decides` - per profile
`{counts, reason, also}`, counts one of `to_fix`, `not_checked`, `passed`, `nothing`, `outside` - from the same
per-row rule the decision counts with, so `.rows[] | select(.decides.filing.counts == "to_fix")` lists exactly
what it counted. Paths are relative to the matter with `/`; `.krokai/last_check.json` «result» points at the last
run's result.json; `krokai agents --result-json` prints the reference as a JSON Schema document, and a selftest
validates a check's result.json against it and names any key nobody described.

**`krokai next` - one computed matter state** (K401). Nothing printed the order of work: each command named only its
own module's next step. `next` lists every `close` step in the order of work, judged as `close --filing` judges -
the ones that block filing first, each with its command and who does it (the client, the attorney, the team or an
agent - K416: a petition workspace with no section waits for the attorney, who chooses the criteria; each step is
open, done, or absent when the matter holds nothing yet for it to judge); `--json` carries a
«schema» number and its reference (`agents --next-json`). The steps live in one function that `close` prints and
`next` reads - the same line of code decides «blocks filing» for both - and nothing is stored: every call reads the
records again. `close` now reads the questionnaire ([13]) and the request list ([14]) too.

**A section is written when a reader sees a character in it** (K447). A petition section that declares criteria and
holds no letter text argues nothing yet (K332, K335: `petition status`'s red «declared, not written» line and the
threshold count). «Letter text» was `bytes.strip()`: a section saved with a UTF-8 byte-order mark, or holding only a
no-break or zero-width space after its block, read as written - three empty sections counted «3 of 10», and one
section declaring three criteria assembled to the mark's 3 bytes and `close --filing` read ALL CLEAR.
`workspace.gives_text` is the one home now: a character that is not whitespace, a control or a format character (the
mark U+FEFF among them). The letter keeps the first section's mark as its first bytes (an initial mark is a signature, the
Unicode FAQ says), and `assemble`'s line-break rule reads a section after its mark.

**The commands in the order of work** (K401b). `--help`, `init`'s «Next» and the matter block print their lists of
commands from one table in `krokai/matter.py`: `COMMANDS` puts every top-level command in its stage of work and
`DAILY` holds the daily ones with their form. All three name `krokai next` first. A self-test holds the table to
the parser both ways and parses every daily form, so a new command cannot reach `--help` without a stage, and the
lists cannot drift apart again (K397 found three kept by hand; K401's `next` had reached one).

**One table of advisories** (K402). The advisories `check` prints beside its verdicts - the exhibit quotes,
figures and stages, the letters that share wording, the evidence record, the salary comparisons, the subsections,
the Policy Manual history - are rows of `run.ADVISORY_TABLE`: a scan, console lines, a REPORT.md section, a
result.json form and a slot on each surface. A new advisory is one row and its module, and the console, REPORT.md
and result.json cannot disagree about it (K346 was a whole item because one surface lacked what another had).

**What a pass rests on** (K414). Under `check --filing` an evidence quotation passes on a file the evidence
record holds with its bytes (K388) - of any origin. The decision now counts the passes by that file (a client
original, a translation, an OCR text, a file an agent saved, one of unknown origin ...) and names the ones
resting only on an agent's or an unknown file - each with what to do, never in the exit code. Measured before:
a fixture matter's `check --filing` passed a quotation held only by an agent's note with the same line as one
held by a client's certificate; two real-matter copies held 293 clean law verdicts each, every one on a law
file with no download record.

**A law file krokai never downloaded** (K417). `krokai intake --existing <file or folder> --how
download|ocr|excerpt|typed [--source URL] --apply` states how its text got here - never a download day - and
`krokai dates` shows it as «stated»; a statement ends when the bytes change, a file whose own first lines say OCR
or passages is refused as a download, and a folder fills only the files not stated yet. Under `check --filing` a
clean law verdict on a law file with no record at all is NOT CHECKED, one on a stated file is named. Measured on
copies of two real matters: one law folder mixed 331 downloaded texts with 135 OCR texts - one word for the
folder would have called the OCR texts downloads; seven statements cleared all 291 NOT CHECKED verdicts.

---

## run and report

`krokai/run.py` — the whole-matter pass.

**Tiers.** Your own writing is not one pile: what gets filed and what sits in a research note fail at
different costs. Tier **D** is this tool's own output and reviewers' answers — still checked, because
a reviewer's invented quotation is worth catching, but never mixed with tier A.

**Every command that can be wrong about the world prints what it looked at.** A checker whose output
is a single number teaches you to trust the number; one that says *"42 source files, 3 with no text
layer, 2 excluded as your own writing"* lets you notice that the folder you meant is not the folder it
read.

**The decision first, then the details, then the decision again.** An AI agent reads `check`'s output through its
harness, and the harness decides what it sees: measured in Claude Code (2026-12), an output past ~30 000 characters
reaches the model as a file path and its first ~2 000 characters when the command exits 0, and as its first ~5 000
characters and a slice ending at character 30 000 - never the end - when it exits nonzero, as every gating `check`
does. So the reading lines go out as the run reads, the decision, its counts and what to do follow them, everything the
run printed while it read comes after as the details, and the same block closes the output for a reader of its last
lines. A PDF library's own log (pypdf's notes on fonts it worked around) goes to `pdf-library-messages.log` beside
REPORT.md - counted in result.json «pdf_library», one «ℹ» line on the console. A run whose library logged nothing (for
example a second run that reads the PDFs' text from the cache) writes no log, its «file» is null, and an older run's log in a report
folder used again is removed. A long advisory family prints its first lines and says where every one stands
(result.json «advice», REPORT.md «What to do»).

**Miss classification.** A `NOT_FOUND` is labelled *evidentiary* (no legal citation nearby — a
reference letter, a news article — or the reference attached to it is an exhibit), *legal and the source is
on disk* 🔴, or *legal but the authority is not in the corpus* 🟡. The three need separate piles, or the big
pile buries the dangerous one. The label is read from the reference ATTACHED to the quotation — on its line,
in its paragraph, in a lead-in ending in «:», heading the paragraph under a block, or in a source line under
it («Source: …», «Link: <URL>») — never from a citation that merely stands nearby, nor from one a signal
introduces («See …» names support, not the source): a quotation attached to nothing beside a law on disk
reads 🟡 *not attached*.
A quotation attached to an exhibit is then asked of that exhibit's own file(s) under casefile.json «exhibits» —
the words stand there, they differ (and how), or they are not in its text — an advisory beside the label, never
the verdict or the exit code.
A sentence that cites ONE exhibit and carries no fact-bank marker has its dates, amounts and numbers held to that
exhibit's text the same way (`EXHIBIT FIGURES`): a figure the exhibit does not hold in any shape is named; table
rows, sentences citing two exhibits, numbers below 10, floors «250+» and page counts are left out, and an exhibit
with a picture page is counted as not compared — measured on two real documents before it was built (right 21 of
28 on a petition letter, 4 of 8 on a filed petition). Advisory, never the exit code; a value swapped inside one
exhibit still needs a banked slice.
Both checks read a figure the same way. A count takes its scale word as an amount does («42.3 million streams»
holds «42,300,000» and back; «a $5-million grant»; a Russian original's «млн»), a letter glued to the digits
(«42.3M») holds either reading because it may be a unit; a year followed by a scale word is a count («1998 million
copies»). A scale word makes ONE value on the slice's side too: «$312» is not held by «$312 million». An amount keeps
its currency: a slice holds it with the same marker (USD / US$ / $, € / EUR, ₽ / RUB / rubles / руб., ₹ / INR / Rs.,
C$ / Canadian dollars, «CAD $700», every ISO 4217 code ...) or as a bare figure (a currency in a table's header), and
a «$» the slice prints alone holds any dollar; a value the slice prints only in another currency is named with the
slice's own words - «$312 million» against «RUB 312,000,000» no longer passes. Both ends of a range are figures
(«$2-3 million» = $2,000,000 and $3,000,000, «200-300 units», «between $2 and $3 million»), a glued minus is a sign
(«-$52 million» is held only by a printed negative), a percent is held by a percent («15%» is not «15 units»), a
decimal comma beside a currency or a scale word is read («€3,5 million», «3,5 Mio. €»), lakh and crore are
multipliers («Rs. 12 lakh» = «Rs. 12,00,000», never «Rs. 12 crore»), a figure after «page» takes no scale, and a
notation krokai does not read («1.234.567 €») is held only by the same characters and named - never dropped.

**`check --courtlistener` — a federal case citation that names no decision is named before anything
is filed (opt-in, network).** Every 2026 sanctions order for AI-assisted filings starts with a case
citation that names no decision at all, and a federal reporter citation (`U.S.`, `S. Ct.`, `F.` to
`F.4th`, `F. Supp.`, `F. App'x` …) was checked by nothing here — the words of a decision you never
downloaded cannot be compared against disk. With the flag, `check` asks CourtListener's citation
lookup whether a decision sits at each one and whether it carries the name the draft gives; a
citation it knows nothing about, or a real citation under another decision's name, gets a red line.
Only the citation numbers leave the machine, never the draft's words; the token is the user's own
(`krokai keys --how`); answers are cached in the matter so a re-run asks nothing again; the
service's published limits are kept. A refusal, a throttle or a dead service reads NOT CHECKED,
never a finding, and nothing here changes the exit code — a run's network weather must not flip a
scripted `check`. A page inside a decision is never a verified citation: a 🟡 line names the page
the decision starts at. Captions written the way practitioners write them — an agency's initials
(«INS v. Cardoza-Fonseca»), the Bluebook's abbreviations, an Attorney General as a party — are read
against CourtListener's spelled-out names. «I&N Dec.» citations stay with the offline EOIR index on
purpose: CourtListener cannot tell the Board from the AAO.

---

## hooks

`hooks/` — three of them, and the argument for their existence is in the README.

### `quote_guard.py` — PostToolUse on Edit/Write

Fires when a long quotation in the language of the law enters a document that gets filed and is not
in the quote bank.

**It does not block.** The file is already written, and blocking would be wrong anyway: a quotation
has to be written down before it can be checked. This is a correction loop.

**It does not run the checker.** Six or seven seconds on every edit is a tax on every edit, and most
edits have nothing to do with quotations. It reminds, and shows exactly what to check.

**It ignores research folders, scratch and archives.** A guard that fires on drafts becomes noise, and
noise is how a guard gets ignored — which is the same as not having one.

**It never repeats itself.** Measured overhead in the original: **75 ms** per edit.

🔴 Its message names **three** things to check, not one: is the phrase in the source; is the address
right; **was a condition cut off**.

🔴 It forces UTF-8 on stderr before anything else. Without it the message arrives as mojibake on
Windows — the warning is unreadable exactly where it matters. Caught on the first test run.

### `bank_queue.py` — Stop

After each answer, extracts quotations of law, drops those already banked, runs the rest through the
same checker, appends to the queue.

**Always exits 0.** A Stop hook returning 2 prevents the turn from ending and can loop.

**This is not automated monitoring.** It contacts nothing and watches no external state; it reads
output already on your disk.

🔴 It shares the "last answer" detection with the answer archiver deliberately — *after the last tool
call the assistant is no longer doing, it is writing*. Two copies of that logic would diverge within a
month.

### `session_anchor.py` — SessionStart

🔴 An audit of a live legal project found there was **no SessionStart hook at all**: nothing met the
assistant at the beginning of a session, so everything that had to happen "on entry" lived in an
instructions file — that is, it was *context*, not a *mechanism*.

🔴 **It emits facts, not orders.** *"The queue has 4 open items"* is a fact. *"You must clear the
queue"* is an instruction arriving from a file the user did not write in this session, and an
assistant properly wary of injected instructions is right to discount it. Facts do not trigger that
defence and are more useful anyway.

It also states **what it did not check**, because a status line reporting only good news is read as an
all-clear.

---

## install

`krokai/install.py` — wiring the hooks into `settings.json` without destroying what is there.

"Add this block to your settings.json" is how people end up with a broken settings.json, and the
hooks are the part that makes everything else work without anybody remembering anything. **A toolkit
whose central mechanism requires a manual JSON edit will be installed with the mechanism missing.**

1. **Merge, never replace.** Other hooks in that file belong to the user and may be load-bearing — a
   secret scanner, an answer archiver. Clobbering them to install a citation checker would be an
   unusually poor trade.
2. **Idempotent.** Ours are recognised by marker, not by position, so running twice does not
   duplicate and `--uninstall` is exact.
3. **Back up first, print the diff, support `--dry-run`.** Editing another program's configuration is
   not a step to take silently.

🔴 **`settings.json` is read when a session starts.** A freshly installed hook does nothing in the
session that installed it. Measured the hard way; printed at the end of every run.

---

## selftest

`krokai selftest` — a behavioural suite that **prints its own count**, no network, no configuration,
no credentials. The count is deliberately not written down here: it changes on almost every commit,
and this file said **81** for long enough to be published that way. A number in prose that nothing
executes is a claim with no error signal — the same defect the tool exists to catch, one level up.
Numbers that *are* written down here (the detector counts above) are the ones a test now reads back
out of this file.

**It builds its own corpus.** A test that needs your files is a test nobody runs, and the interesting
assertions are about *specific text*.

🔴 **Expectations are derived, not copied.** Where a test asserts something about data that ships —
the packs, the detector tables — it computes the expectation rather than restating it. Measured
elsewhere: adding a fourth item to such a list turned four *correct* tests red because the tests had
the list hardcoded. A test that duplicates configuration is a second home for it.

**Four real defects in this toolkit were found by its own self-test before any release:** an inserted
negation reported as ALTERED rather than OPERATOR; a hyphenation problem reported as the drafter's
punctuation rather than the corpus's damage; a mutation sample that exercised one mutation out of
seven; and `SCATTERED` classified as both dangerous and clean.

**Two more were found by the first run against real sources:** the tool's own quote-bank template
being extracted as a quotation of law, and a bare *"punctuation differs"* that named no character.

---

## The incident log

Every measured failure referenced above, in one list, for the reader who wants the evidence rather
than the design.

| # | what happened | what it produced |
|---|---|---|
| 1 | A model fetched the right page, cited the right URL, invented the rule text. Live check: 0 occurrences, three distinctive phrases at 0/0/0 | the whole tool |
| 2 | An analytical file inside a statutes folder; quotations verified against themselves. 87.2 % where honest was 75.6 % | per-file corpus screening |
| 3 | The tool's own archived report inside the drafts folder: **1 443 of 1 606** misses from one file | tier D + a sentinel stamp |
| 4 | `shall` → `shall not` scored 86.6 % similarity and passed an 85 % threshold | word-level diff |
| 5 | **10 of 592** verified quotations stopped one clause before a limiter, one in a filed document | `TRUNCATED_CONDITION` |
| 6 | An ellipsis quotation hiding the words that narrowed the rule to a class the client was not in | `ELLIPSIS_HIDES` |
| 7 | Comparing first occurrences across the corpus: **26 false** splice accusations against 4 real | one-document, in-order test |
| 8 | A decision quoted under another decision's footnote number, with the limiting clause removed, from a case that came out the other way | the bank's mandatory field |
| 9 | A blanket hyphen rule corrupting `pre- and post-production` in the corpus | line-end anchoring |
| 10 | `pre- sented` in a court reporter → false NOT FOUND on a byte-correct quotation | `dehyph` on both sides |
| 11 | Scrape footnotes mid-sentence → verbatim manual quotations could not match | `strip_scrape_artifacts` |
| 12 | Two scrape vintages, two footnote strings; matching one made a real fix look like nothing | both patterns, bounded `.` |
| 13 | One PDF engine inflating a controlling opinion by **51 %** in split tokens | two engines, fewer-tokens wins |
| 14 | A scraped agency chapter holding **4 of 6** bullet points; the flagged quotation was right | "a flag can mean the corpus is wrong" |
| 15 | `&#xA7;` → `S` making `§ 103.2` unfindable | entity unescaping |
| 16 | grep blind to **67 PDFs, 35 %** of a law library | sidecars |
| 17 | **16 turns** with legal quotations and zero bank entries; worst turn 65 quotations | the hooks |
| 18 | The checker ran in one stretch of answers and **zero times** in the rounds either side | *rules fire by topic, not by rule* |
| 19 | **2 of 8** bank entries flagged NOT FOUND because the source was never downloaded | the library index |
| 20 | A same-surname decoy case accepted: right name, right court, wrong everything else | `prove()` |
| 21 | A DOB pattern firing on the sentence documenting it | value-shaped patterns + negative controls |
| 22 | A 60-character "mask" over a 48-character key | substitution, never truncation |
| 23 | A key printed in full by an exception message while the output file was clean | scrub at the choke point |
| 24 | `passport no\.\b` unmatchable — four separate instances | delete the trailing `\b` |
| 25 | A search returning **~400 characters per "page"**; a title reconstructed with the meaning inverted | snippet warning |
| 26 | A question containing a fragment of its expected answer; **five channels agreed** with the asker's own error | `anchor_warnings()` |
| 27 | A policy refusal that still emitted the completion marker and passed every mechanical check | research framing + reading the answer |
| 28 | A manual unchanged for two years while the programme was suspended by other means | the two-question rule |
| 29 | Right words, wrong pincite — headnote quoted, opinion cited | **named beside the verdict** where the file prints its pages (K111b); elsewhere needs a reader |
| 30 | A verdict list where one verdict was both dangerous and clean | a self-test invariant |
| 31 | The second opinion split into a separate program, taking four **trust** controls with it | `consult.py`; the line redrawn (three of the four returned; the record of what was sent was cut instead) |
| 32 | A grader reading prose, marking FAILED the honest refusal its own brief asks for | machine codes + 5 negative controls |
| 33 | Snapshot URLs lower-cased on one side only — the historical-edition check **could never fire** | lower-case both sides |
| 34 | A harness and a built-in channel about to ask the same vendor the same question twice | the double-spend guard |
| 35 | The completion marker not passed to the delegated harness — every complete answer would read as truncated | pass it, and say why |
| 36 | `--harness-args` accepted and silently ignored | wired through |
| 37 | "Quote the section IN FULL" demanded of a brief containing no statutory text at all | `applies_when` on every requirement |
| 38 | `krokai --version` printed **0.1.0** while the changelog documented **0.2.0** — the executed copy was the stale one | `__version__` checked against the newest changelog heading |
| 39 | Three shipped documents said **11** personal-data detectors; the table had **12** | the counts are read back out of the documents |
| 40 | 🔴 The guard for incident 39 **could not see** the sentence that carried the number: a falsified `99` passed a clean run | coverage asserted, not only correctness |
| 41 | A rename left the tier-D stamp under the previous product name — every existing report would have rejoined tier C (incident 3) | one stamp written, several recognised |
| 42 | A supported partial install killed the self-test with no verdict; `SystemExit` does not derive from `Exception` | a named failure that says what still works |
| 43 | The Russian README was two sections behind the English one — including the **prior-art table**, so it presented a tool with no precedent | the two versions must credit the same outside projects |
| 44 | "Run the suite before you push" is a rule, and rules fire by topic | the suite runs in CI, executed by the harness |
| 45 | The CI step checking that `doctor`'s status agrees with its exit code **died on its own first run** under `bash -e`, and the tool was fine | `cmd \|\| rc=$?`, never `cmd; rc=$?` |
| 46 | 🔴🔴 A **substring** test on domain suffixes graded `www.milano.it`, `uscis.gov.ru`, `law.gov.cn`, `www.mil.kg` and `ecfr.i0.gov.cm` as **official law** — `.mil` is inside `milano`. `primary` is the strongest word this tool has | label-anchored suffix matching; host parsed by `urlsplit`, not by hand |
| 47 | A citation to a **government-lookalike** host was graded `other`, which carries no warning, so the round came back `OK`. The three measured shapes are live domains, not hypotheticals | a `lookalike` bucket, threshold-free: an official *label* on a host that ends somewhere else |
| 48 | 🔴 `NO_TELEMETRY` graded, so with an external harness installed **every** answer was `DIRTY` forever — and the console printer skipped that one code, so the verdict had no printed reason | instrument codes are reported and printed, and do not grade |
| 49 | The analytics penalised `DATED_EDITION_CITED` while the brief never asked a reviewer to check whether a codification was in force — an instrument stricter than its instructions | every grading code must have something in the brief it grades against, asserted by a test |
| 50 | 🔴 Two negative controls removed the corpus window clamps and the suite stayed **green**: the assertion was made where the damage is *read*, and every caller cuts the window at a sentence boundary first | clamps asserted on `Corpus`, at both ends, plus a test that the clamp is reached |
| 51 | `VERIFIED` said *"present word for word in a primary source"* while measuring *"present in a file you put in a folder"* — this toolkit's own headline defect, turned inward. Four outside reviewers named it independently when asked what the design could not see | the verdict says which of the two it means |
| 52 | `prove()` returned the same bare `False` for *failed* and for *nothing was asserted* — so a statute, which has no party, could never be proven and was never told why | not-checked is reported as not-checked |
| 53 | 🔴 `python <clone>/krokai …` — the exact command the install document prescribes — had **never worked**: directory-run gives `__main__.py` no parent package, and every earlier test ran `-m` from inside the clone, where the cwd quietly supplies what the documented command does not. Found by executing the document end-to-end in an empty folder | `__main__.py` bootstraps `sys.path`; the self-test runs the package directory from a foreign cwd |
| 54 | 🔴 `file_matches` compared numbers as substrings: part **245** claimed `8CFR-1245.2-EOIR.xml` and `part-245a`, `usc 255` matched inside `1255` — and the address layer then **blessed** the wrong file. In the sister project the same class showed a 7 KB EOIR twin as the source for the most-cited provision of a filing | number tokens in two name forms at once — flattening finds `PM6020199…`, separators tell 245 from 245a |
| 55 | The name rule for numbered policy memoranda had **never fired once**: the captured `602-0199` kept its dash, the flattened filename lost its own, and the two could not meet | both sides of a comparison get the same folding |
| 56 | 🔴 A truncated-but-alive PDF extraction **beat a complete one**: "fewer tokens = fewer split words" let 50 words win over 5 000. A single shared threshold was tried first and a control sat exactly on it | truncation measured in characters, splitting in tokens — two axes, not one number |
| 57 | Two different quotations sharing their first 60 characters read as **one banked entry**, so the second silently never reached the queue — regulatory prose is full of shared openings | `in_bank` compares the whole quotation, both sides through the same stripping |
| 58 | 🔴 Hyphen-grouped A-numbers and receipt numbers — the way real notices write them — walked through the outbound gate: rule and probe shared the same fused-spelling assumption, so the probe verified only itself. In the sister project this was a live leak to five vendors before it was a finding here | grouped forms in rule, probe and negative control |
| 59 | `uscis.com` — the exact agency name in a foreign zone, not a typo — walked past a lookalike detector that only knew the `gov`/`mil` labels | packs declare `official_domains`; a configured NAME worn as a whole label is flagged; the misspelling residual is printed, not closed |
| 60 | A correction applied to a memorandum body **missed the exhibit caption below it** — one file quoted the same provision both complete and truncated, and the truncated copy sat where the officer looks first | "one provision, two texts": clean and flagged quotations of the same address are paired in the report |
| 61 | The compact-surviving assistant block shipped as a template since 0.1.0 and **nothing in the install path ever placed it** — the piece that survives a `/compact` was exactly the piece nobody installed | `krokai init` writes it between markers; `doctor` reports it and the hooks, each with the exact command when absent |
| 62 | 🔴 The extraction chooser fired in the **wrong direction**: with a complete primary and a truncated ALTERNATE, "more tokens than the other side" read as "primary split words" and the truncated copy won. And its hair trigger (1.01×) let two line-break hyphens hand the round to a text missing a paragraph | truncation needs both axes to agree, tested in both directions; the split trigger is 1.15×, under the measured +51 % and above artefact noise |
| 63 | `write_claude_block` had three corruption vectors, each traced by a reviewer from the quoted code before any client paid: an orphaned marker deleted the user's text under the word "refreshed"; a non-UTF-8 file was transcoded wholesale to U+FFFD; a CRLF file flipped to LF end to end | unbalanced or duplicated markers and non-UTF-8 files are **refused with instructions**; line endings are preserved; the write is atomic |
| 64 | The `245a`-part veto only looked at token-initial tails, so `part245a` — no separator between the word and the number — walked past it; and the dashed memorandum needle had never met a flattened filename at all | digit-only lookbehind on the veto; both sides of every filename comparison get the same folding |
| 65 | 🔴🔴 The write-up of incident 58 illustrated it with the applicant's **real** A-number and receipt number, in four tracked files — and they were the POSITIVE FIXTURES, so the detector fired on them, the suite went green, and **the passing test was what kept the values in the file.** Published for ~6 hours; 0.5.0 withdrawn | one `FICTIONAL` table; a self-test that scans every file in the repo with the project's own detectors and allows only those VALUES — never a filename |
| 66 | 🔴🔴 The surname redaction **did not exist**. `README` promised it, `FEATURES.md` explained where to configure it, `name_patterns()` was correct — and `gate()` had no parameter for it and `config` had no key, so a brief with the client's full name passed and the gate printed `clean`. Every probe called `scan()` directly and supplied what the product did not | `surnames` threaded config → gate → prepare → run_round; the count is printed **including zero**; the regression test runs the real CLI end to end |
| 67 | 🔴🔴 `krokai quote` and `krokai check` disagreed on 5 of 6 realistic pastes. Not found-vs-missing: markdown residue turned `TRUNCATED_CONDITION` into `PUNCTUATION` — **the most dangerous verdict downgraded to a cosmetic one**. One normaliser, three pipelines | `check()` prepares the quotation itself, so no caller can forget |
| 68 | 🔴 `strip_markdown` deleted `* * *` — the CFR omitted-text marker — from the quote side, while the corpus side deliberately kept it. Half of an asymmetry that was reasoned about in writing, from one side only | markers held and restored verbatim; the control is that two ADJACENT bold spans still strip, which the obvious pattern breaks |
| 69 | 🔴 A source under 200 characters was dropped and the user told to **OCR a `.md` file**. The floor asks "did extraction fail?", which is a PDF question; a real short provision came back `NOT_FOUND`, this tool's fabrication signal. Found because my own test fixture fell under it twice in two rounds — a trap that catches the author of the tests twice is a defect in the tool | the floor applies only to extracted formats; short text sources are indexed AND reported, so a placeholder is still noticed |
| 70 | 🔴 A **filled** PDF form read as a blank one: values live in `/AcroForm /Fields` as `/V`, not in the page content. Measured in the sister project on the actually-filed I-485 — 765 fields, 455 filled, none extractable. And its thin text layer made the tool advise OCR on a file with no image | `read_pdf` appends `name = value` per filled field; empty fields are not invented; a form is no longer called a scan |
| 71 | 🔴 An exception's message and a channel's stderr reached the report cut to 200 characters — and this project's own docstring records that truncation is not a mask. `scrub()` looked like dead code because the port had dropped exactly these call sites | both scrubbed at the choke point; a probe assembles a key, raises it, and asserts it does not survive |
| 72 | `NOT_FOUND` meant two things and its explanation admitted it: *"not downloaded, or invented"*. 20 of 37 red items on a real filing were sources absent from a corpus of law by construction, and the real misses hid among them | `NO_SOURCE_ON_DISK` in a third bucket — never a pass; reachable only when the address resolves to nothing, so a cited-and-present source still reads `NOT_FOUND`, louder |
| 73 | 🔴🔴 **A DIFF THAT DELETES A SECRET STILL CONTAINS IT**, and the gate's own false positives were the camouflage. The review brief for this very release was refused twice: once on the key-shaped literals in `redact.py`'s removed lines, then on **fifteen** spans that genuinely were documented fictional values — at which point `--allow-pii` is the obvious move. Checking mechanically instead found **five spans it could not account for: the real A-number and receipt, on the removed lines of `selftest.py`.** The fifteen harmless matches hid the five real ones | no removed line matching ANY detector enters a payload, whatever the file; and an override is taken only after a mechanical check that every match is a value in `FICTIONAL` |
| 74 | 🔴🔴🔴 **THE MAIN GUARD WAS DEAD, AND THE HALF THAT WAS FIXED ON DAY ONE IS WHY.** `_bootstrap` forced UTF-8 on stderr and stdout from the project's first hour, with a docstring explaining that a mojibake warning is unreadable exactly when it matters. It never touched **stdin**. The harness sends UTF-8 bytes; `sys.stdin` decodes in the console code page, which is single-byte and therefore never raises — the JSON parses and every non-ASCII character silently becomes something else. Measured one variable at a time: UTF-8 in → exit 0 silent; the same bytes with `PYTHONIOENCODING` → exit 2 fires; **an ASCII path and an ASCII matter with curly quotes in the quotation → exit 0, silent.** The trigger is `U+201C`, which is what a model emits. The lesson generalises past encodings: **the visible half of a symmetric defect gets fixed immediately and the invisible half survives indefinitely** | read `sys.stdin.buffer` and decode explicitly; and `quote_guard` writes one log line per invocation, including the quiet ones, so that "nothing to report" and "dead" stop being the same observation |
| 75 | 🔴🔴 **The tool's own sidecar was indexed as primary law, and its warning header verified.** `krokai sidecar` writes into a sources directory, `Corpus` walks `.md`, and nothing in the file said what it was. `check()` returned a CLEAN verdict for *"Page breaks, signatures and exact layout exist only there"* — this package's own template — citing the sidecar as the source. The mechanism to prevent it already existed and had never been applied to the one generator that writes into the library | the sentinel goes in the sidecar header, in the CONTENT, never a rule about the name or extension; `bank_queue` passes the same sentinel, so the hook and `krokai check` stop grading against two different libraries |
| 76 | 🔴🔴 **The AcroForm reader added one release earlier put a certificate chain into the corpus.** Every govinfo PDF is signed; a `/Sig` field's `/V` is a *dictionary*, and `str()` of it is kilobytes of PKCS#7. Measured on a signed fixture: 4 267 characters, from which *"U.S. Government Printing Office, Washington"* came back **VERIFIED as law**. The shape to remember is that fixing a false negative by widening what gets indexed widens it too far unless something says stop | two independent tests — the field type, and a refusal to stringify any non-scalar — with the `Off`-in-a-text-field and unticked-checkbox controls both kept |
| 77 | 🔴 **A 40-page scan read as a document with a text layer.** The floor compared the whole document against 200 characters, so per-page furniture accumulated and the longer the scan the safer it looked: 7.8 characters a page over 40 pages passed as readable, and the biggest scan in a matter is the one the OCR list would not name | a per-page rate as well as a total, applied from three pages up so a genuine one-page proclamation is not condemned |
| 78 | 🔴 **The soft hyphen.** `U+00AD` renders as a hyphen only where a line breaks and as nothing elsewhere, so it is never part of the text and it defeats every comparison and every search invisibly. A correct quotation came back `PUNCTUATION` instead of `VERIFIED`; plain search for the word missed in the sidecar. A sister project measured 709 of them in one library, all at line ends, and its indexer deleted the character *before* joining — so there was nothing left to join and `applica`, `tion` entered its word list as words | the character and the line break are removed together, then the bare character; zero-width space, ZWNJ and ZWJ likewise. `strip_invisibles()` is shared with the sidecar writer, which needs the repair without the whitespace folding |
| 79 | 🔴 **A failed download could verify as law — the other side of incident 69.** Indexing short sources rescued a real 71-character savings clause and simultaneously indexed a scraped `404 Not Found` body, from which a phrase then **verified**. Both halves are true, so neither obvious answer is right: **length was only ever a proxy** for "the download failed", and a failed download says what it is | the test is on the content, in two tiers — strings only a server says fire anywhere, ordinary English like *access denied* only when it is essentially the whole file. The second tier exists because this project's own negative control caught the first draft firing on a due-process sentence about access being denied |
| 80 | 🔴 **A credential wrapped at a space walked through the gate.** The whole-text pass folded with no separator, which recovers a break *inside* a token and loses one *at a space*: the standard HTTP authorisation header with its scheme keyword at the end of one line and the credential at the start of the next folds without the space the pattern requires, so the gate printed `clean`. The reviewer who named the class offered four worked examples and **every one was wrong** — `-----BEGIN RSA \nPRIVATE KEY-----` still matches because `[A-Z ]{0,24}` absorbs `RSA`. Right finding, wrong proof, separated by running it | both joins are tried. The cost is stated rather than hidden: the empty join can fuse two unrelated lines into something key-shaped, and this class has no override — so a folded-only finding says it was folded and names both lines, because a gate the reader cannot act on is a gate that gets worked around |
| 81 | 🔴 **A row added to the library index landed below the table.** Markdown stops rendering a table at the first non-row line, so on a file that ends in prose the script printed "row added" — true, and useless. An invisible index entry is the same as none: the source is downloaded again, and its absence turns an honest quotation into a `NOT_FOUND` | inserted after the last table row, refused loudly when there is no table, written atomically |
| 82 | 🔴 **A query string destroyed a downloaded file's extension.** `title-8.xml?part=245` was saved as `title-8.xml-part-245`, which `read_any` does not recognise — so XML tags were never stripped and `&#xA7;` never unescaped, putting `S 103.2` in the corpus while every quotation says `§ 103.2`. Found by this module's own end-to-end run, which started producing quotations made of markup | the extension is a dispatch key, not decoration: the query goes in the stem |
| 83 | 🔴🔴 **A dated-edition marker bought an official stamp on any host.** The snapshot patterns are path and query fragments — `/annual/`, `?date=` — matched as substrings of the whole URL ahead of every host test, so `evil.com/historical/report.xml` was labelled **OFFICIAL BUT DATED**, downloaded with no `--allow-unknown-source`, and written into the library index with that phrase. 5 of 5 hostile URLs took the label. The second half of the substring bug fixed in 0.4.0: that round fixed the `primary` branch and left the branch that runs *first* | a pattern naming a host vouches for itself; a bare marker only qualifies a host already vouched |
| 84 | 🔴🔴 **The fix for a false negative deleted real law.** Moving the placeholder test out of the length branch let a 900-character bot wall be caught — and left tier 1 firing at every length, so ~10 000 characters of statute plus one scraped `Please enable JavaScript` footer excluded the whole document, and every correct quotation of it would read `NOT_FOUND`. The entire existing suite passed, because every control in it was short | fires anywhere in a document small enough to *be* an error page; above that it needs a second, distinct marker |
| 85 | 🔴 **A repeal is 22 characters, and the revision diff dropped everything under 25.** An operative sentence is short *because* it is operative — a fee, a deadline, an effective date. The floor was aimed at fragments left by splitting on the stop inside `U.S.C.` | a fragment is identified by having no internal space, not by being short |
| 86 | 🔴 **A relocated sentence read as no change at all.** A set loses order, so moving a conditioning sentence into another subsection reported `0 gone, 0 added, 100 % unchanged` — and the bank check agreed, because the words really are still in the file | `moved` is reported alongside, never folded into the similarity number |
| 87 | **A constant that cannot be varied from outside cannot be measured from outside.** The unwrap width was a local, so measuring what widening it costs set an attribute nothing read and returned an identical 0 findings at widths 3, 4, 5 and 6 — indistinguishable from a safe change | the width is module level, and the measurement that followed moved it 3 → 5 |

---

## What is deliberately not covered

- **Whether a rule is still in force.** The checker compares against your disk. A repealed regulation
  verifies perfectly. Nothing here touches the network.
- 🔴 **Whether the file on your disk is what it claims to be.** This is the largest uncovered area
  and it deserves more than a line, because four independent outside reviewers, asked separately
  what this design was structurally unable to see about itself, all four answered with it. The
  corpus is a set of downloads whose provenance is **asserted, never proven**: no signature check,
  no publication-date check, no chain of custody, nothing that ties the bytes to an official origin.
  A wrong-year edition, a silently truncated scrape, an unofficial compilation saved under an
  official name, or a file fetched from a lookalike domain will all verify exactly as well as the
  law does — and every mechanism added since makes that verdict *more* confident, not less: a
  manifest fingerprints the wrong bytes faithfully, and the neighbours filler extracts context from
  the wrong document faithfully. One reviewer put the mechanism plainly: *probing requires an
  independent reference, and there is none in the loop.* What the tool does instead is keep the two
  claims apart in its own vocabulary — `verified` now says *in a file in your sources folder* — and
  make the library's retrieval dates visible. That is honesty about the gap, not a fix for it.
- **Whether a quotation is apt.** `VERIFIED` means the string is present, not that it supports the
  proposition it is cited for.
- **The right words under a pincite to the wrong page of the right document** (incident 29). A
  published checklist quoted a decision's editorial *headnote* while citing the page of the *opinion*,
  where the sentence differs by one word that mattered. Both sentences are genuinely in the PDF. **No
  string comparison can catch this, and the verdict never will.** Since K111b a reader beside it does,
  where the file proves its pages: an I&N Dec. or Federal Register citation whose address names the
  file has its pincite compared with the printed page of the match (`check`: a console line and
  REPORT.md «Pincite and printed page disagree», never the exit code). A file that prints no page
  numbers, a section citation and «Id.» still need a reader — a person, or a model given the source
  window and asked two specific questions: *is the address right* and *was a condition excised*.
- **OCR.** Files without a text layer are listed for you to run through a real OCR engine. 🔴 Never a
  language model: it produces plausible text, plausible text becomes a quotation, and the quotation is
  then treated as the primary source.
- **Deciding what your matter needs.** The queue asks; you answer.
