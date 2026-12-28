# KrokAI Law — free citation and evidence checker for USCIS petitions drafted with AI

[![selftest](https://github.com/igorsaevets/krokai-law/actions/workflows/selftest.yml/badge.svg)](https://github.com/igorsaevets/krokai-law/actions/workflows/selftest.yml)

**AI drafts the petition. KrokAI Law holds every quotation to the law on your disk and every fact to the exhibit it came from — and names what nothing holds, before you file.**

*English · [Русский](https://github.com/igorsaevets/krokai-law/blob/main/README.ru.md) · [简体中文](https://github.com/igorsaevets/krokai-law/blob/main/README.zh-CN.md) · [Español](https://github.com/igorsaevets/krokai-law/blob/main/README.es.md) · [हिन्दी](https://github.com/igorsaevets/krokai-law/blob/main/README.hi.md)*

<div itemscope itemtype="https://schema.org/SoftwareApplication">

<span itemprop="description"><strong itemprop="name">KrokAI Law</strong> is a free, open-source command-line workspace for a USCIS petition written with an AI assistant. It compares every quotation with the law you downloaded, ties every date, amount and number to the passage of the exhibit it was sliced from, keeps the petition criterion by criterion with the evidence each one holds, and names what differs, what is missing and what nothing holds — before anything is filed. It runs on your computer: the check uploads nothing of yours, and no AI model decides a verdict.</span>

| | |
|---|---|
| **The pain** | ChatGPT, Claude or Gemini drafts a USCIS petition, an RFE response or a brief in minutes — and some of what it puts in quotation marks is not in the source (an AI "hallucination"), some of what it states as fact — a date, an award, a salary — is in no exhibit. An invented quotation or fact looks exactly like a real one, and the person who signs pays for it |
| **The problem** | checking by hand means opening the source for every quotation and the exhibit for every fact, and "is the case real?" checks miss the commonest defects: a condition cut off, `may` where the rule says `must`, the right words under the wrong citation, a figure from another year |
| **The value** | every quotation of 45 characters or more in what you file is confirmed word for word in your copy of the source — or named, with what differs and the page it stands on; every fact marked `[F-012]` is held to its exhibit's own words; each criterion shows what its evidence holds and what is still empty — before anything is filed; shorter phrases are listed as not examined, so nothing is skipped silently |
| **The solution** | keep the law in one folder (`krokai fetch` downloads it byte for byte, no AI model in between), record the client's documents as they arrive (`krokai evidence add`), slice the facts from them (`krokai facts add`), keep the letter as sections per criterion (`krokai petition init`), and run `krokai check` — `krokai next` says what is left |
| **The price** | free, <a itemprop="license" href="https://github.com/igorsaevets/krokai-law/blob/main/LICENSE">MIT licence</a>, no account, no API key |

</div>

**"AI without hallucinations"?** No assistant can promise it. Legal research providers described their
methods as "eliminating" or "avoid[ing]" hallucinations, or guaranteed "hallucination-free" legal
citations; a study of those research tools, evaluated in early 2024 on legal-research questions and
titled *Hallucination-Free?*, found that the tools of LexisNexis and Thomson Reuters "each hallucinate
between 17% and 33% of the time" ([Magesh et al.](https://arxiv.org/abs/2405.20362)). That is an error
rate of research answers, not of quotations in drafts — and it shows what such a promise is worth. What
you can have is a filing in which every quotation and every fact was compared with its source, or
named as not compared, before it went out. That is what this tool is for.

## Use case: an EB-2 NIW petition drafted with AI

A self-petitioner has an assistant draft the petition letter. Before filing, they save the two sources
the letter relies on — 8 CFR 204.5 from eCFR and *Matter of Dhanasar*, 26 I&N Dec. 884 (AAO 2016), from
EOIR — and run one command. A real run on a four-quotation demo letter, written to show each verdict
(its wrong quotations are deliberate demo text, not a sample of real drafts; output shortened):

```text
$ krokai check
corpus: 2 files, 0.1 MB of text

verdict                   A filed B guides C research  D tool
!! truncated condition          1       0       0       0
!! operator                     1       0       0       0
!  not found                    1       0       0       0
OK verified                     1       0       0       0

🔴 needs a human in tiers A+B: 3
```

The columns are tiers, sorted by what a wrong quotation costs: A — what you file and what it rests on,
B — guides and checklists, C — research and outside reviews, D — the tool's own output and reviewers'
answers. `REPORT.md` names what differs in each flagged quotation:

| the draft says | the check says |
|---|---|
| "The director may exempt the requirement of a job offer, and thus of a labor certification, for aliens of exceptional ability in the sciences, arts, or business." 8 CFR 204.5(k)(4)(ii) | **truncated condition** — the source continues: «if exemption would be in the national interest…» |
| "the petition may be accompanied by at least three of the following:" 8 CFR 204.5(k)(3)(ii), the exceptional-ability evidence | **operator** — `may`, `must` |
| "an endeavor in a STEM field is presumed to have national importance for the purposes of the waiver." *Matter of Dhanasar* | **not found** — the cited source IS on disk and these words are not in it |

The fourth quotation, the first prong of *Dhanasar*, is in the decision word for word. Three findings to
review before filing: the tool names what differs, and whether the petition still holds is for you or
your lawyer to judge. `krokai close`, the end-of-round check, says ALL CLEAR only when a `check` has read
every filed document as it is now, and that line names what it covered: the quotations of the filed
documents - never the argument or the package.

**It is not a lawyer and gives no advice.** `verified` means the words are in your copy of the source —
not that the rule is still in force ([what `verified` does not mean](#the-verdicts-in-plain-words)).

## What it does today

The work in the order it happens with a client - `krokai next` lists each step for your matter, with who does
it. Some of it is on `main` ahead of the latest PyPI release: the
[CHANGELOG](https://github.com/igorsaevets/krokai-law/blob/main/CHANGELOG.md) names what is not released yet.

- **The law you rely on.** `fetch`, `fetch-precedent` and `fetch-aao` download a regulation, a Policy
  Manual chapter, a precedent or an AAO decision byte for byte, no AI model in between (a precedent is
  kept only if the party, subject and court you name are in its text; an AAO decision only if its own
  first page proves its id); `aao find` points at AAO decisions that discuss a criterion; `dates` says
  how old each copy is; `library --refresh` and the opt-in `check --ecfr` and `check --pm-history` name
  what the publisher has changed since your copy; `research` logs every search for law.
- **Every quotation.** The words of every quotation of 45 characters or more, against the copies on your
  disk — after undoing what PDFs and web pages do to text (ligatures, soft hyphens, line-wrap
  hyphenation, typographic quotes) — and what comes right after them (`but`, `unless`, `if`, `provided
  that`); shorter phrases are listed in `REPORT.md` as not examined. The verdict names what differs, the
  page the source prints and a pincite that points elsewhere; in an I&N Dec. decision, the opinion, the
  headnote only or a dissent. I&N Dec. citations are read against EOIR's own lists, offline; federal
  reporter citations through CourtListener, opt-in, sending only the citation numbers.
- **The client's documents.** `evidence add` records each file as it arrives — its sha256, who handed it
  in, the day received — and names an original that changed or vanished; `evidence derive` records a
  translation with its certificate; `evidence text` lists picture pages, an OCR layer that reads as
  look-alike letters and documents with no translation recorded; `capture` keeps a web page with the
  address and the time it was read; `labels` stamps exhibit labels on copies, every page proved
  unchanged; `check-exhibits` and `petition index` keep the exhibit list, the citations and the files in
  step.
- **Every fact.** `facts add` slices a date, an amount or a number from its exhibit, and `check` holds
  each sentence citing `[F-012]` to that slice; `facts import` takes an outside extractor's table (a
  sheet, a chat model's table) and banks only the rows it located in the exhibit itself. A salary
  comparison sets the person's pay and the wage benchmark side by side — occupation code, period, place,
  currency, statistic — and never says whether they may be compared.
- **The petition, criterion by criterion.** `petition init <category>` keeps the letter as one section
  per criterion — EB-1A, EB-2 NIW, EB-1B, O-1A, O-1B. Each criterion of EB-1A, O-1A and EB-2 NIW (with
  the EB-2 base and the first prong of *Matter of Dhanasar*) has evidence slots — an award and its
  grantor, an article and its outlet, a membership and the rules it was admitted under — that say what a
  slice holds and what is empty; `petition status` and `petition map` show it: presence only, never a
  verdict or a count toward the threshold. `agents --petition <category> --criterion <id>` prints the
  research protocol for one criterion.
- **The client.** `questionnaire make` writes the client questionnaire and `requests make` the document
  request list, both from the category; `card` sets the client's data (names, dates of birth, passport,
  employers) side by side wherever it occurs — the answers, the exhibits, a filled I-140 or I-765;
  `letters` keeps the support-letters register: who signed, how they know the client, the CV, each
  sliced from the letter itself; `check` names letters by different signers that share long runs of the
  same words.
- **One decision before filing.** `check --filing` makes the exit code one decision: an evidence
  quotation passes only when its own exhibit holds the words, a removed exhibit never passes, and nothing
  checked is never a pass; `close --filing` gates on it. `decide` records what a person decided (the
  criteria the letter argues, the flagged passages read); `SIGNER.md` is one page for whoever signs — what
  was compared and what a person must still read. An unfilled template placeholder is named, and `close`
  refuses on it.
- **Your argument against your own bank.** `coverage` names a draft that rests on a rule your bank marks
  against you; `appendix` rebuilds the legal appendix with a fresh check of every entry.
- **What leaves your computer.** `gate` stops credentials and personal identifiers before anything is
  sent to an outside AI — reading a Word file, a PDF and every part of a package, comments and tracked
  deletions included.
- **A second opinion.** `review` asks several models and checks *their* quotations the same way;
  `check --judge` (opt-in) lets a model reorder the reading list, never a verdict.
- **Automation.** Hooks run the check when your assistant writes a quotation; `krokai upgrade` updates a
  pip, pipx, uv tool or git install.

## Coming next (not in the tool yet)

Planned, roughly in this order, and the tool moves faster than this page — the
[releases](https://github.com/igorsaevets/krokai-law/releases) say what has shipped:

- **The rest of the I-140 criteria** — the second and third prongs of *Matter of Dhanasar* for EB-2 NIW
  (the person's position to advance the endeavor; the balance of the waiver), then EB-1B's six criteria
  and O-1B's, each with its evidence slots and research protocol.
- **The filing day** — each form's edition, the fee and its payment form, the signatures, read on the
  day and never stored; a snapshot of what was filed (the letter, the exhibits, the law and the check
  record, hashed once).
- **After filing** — a received RFE or NOID read into its requests, its deadline and the authorities it
  cites, and the response mapped request by request; after a decision, an appeal or motion workspace
  built from the denial's grounds.
- **The demo matter in this repository** — the letter and the two public sources above — so you can run
  the example yourself.
- **An MCP server**, so an AI assistant can call the check directly rather than through a terminal.
- **A one-quotation check in the browser** with nothing to install, and an installer for people who
  never open a terminal.

## Start in a minute

```bash
pip install "krokai[all]"     # PDF, DOCX and web fetch; a bare `pip install krokai` has none of them
cd /path/to/your/matter
krokai init .
krokai check
```

**No programming needed** — one command in a terminal, or an AI assistant that can run commands on your
computer (Claude Code, Codex CLI and the like): send it this repository's link and say *"install this
for me, including the hooks"* — [INSTALL-FOR-AI.md](https://github.com/igorsaevets/krokai-law/blob/main/INSTALL-FOR-AI.md) is written for the assistant, and
it verifies its own work at the end. A chat in a browser cannot install it. No account, no API key.
Five install methods, including plain file copy for a locked-down work laptop: [INSTALL.md](https://github.com/igorsaevets/krokai-law/blob/main/INSTALL.md).
Updating, and the one request the tool makes on its own: [below](#updating-and-what-goes-over-the-network).

## Who it is for

- **People who write USCIS petitions** — EB-2 NIW, EB-1A, O-1, I-140, I-485 adjustment of status, RFE
  responses — on their own or in a small practice, with an AI assistant.
- **Immigration attorneys and paralegals** who sign what an assistant drafted. The built-in citation
  packs cover the INA, the CFR, the U.S. Code, the Federal Register, USCIS policy, the FAM and Board
  precedent.
- **Anyone filing legal text with quotations in it** — a tax pack ships too, and adding your own body
  of law is a JSON file, not a code change.

## How it differs from a citation checker

Most citation checkers answer "does this case exist?" A few commercial ones also compare a brief's
quotations with the cited case in their own databases (see
[what already exists](#things-that-already-exist-and-how-this-differs)). KrokAI Law:

- **checks the words**, not just the citation — and what comes right after them (`but`, `unless`,
  `except`), because a quotation that stops one clause early states a different rule;
- **checks the law a petition rests on** — regulations, the Policy Manual, AAO and BIA decisions, the
  FAM — in the exact copies you rely on, with the page each word stands on;
- **keeps your client's text on your computer**: the check runs locally, and an outbound gate stops
  credentials and personal identifiers before anything is sent to an outside AI;
- **is deterministic**: a verdict is a text comparison, never a model's opinion — the same draft gets
  the same answer;
- **is free and open source** (MIT), with no account and no API key.

## Questions people ask

### Is there an AI without hallucinations for legal writing?

Not one you can take at its word: legal research tools advertised as "hallucination-free" were measured
hallucinating between 17% and 33% of the time on legal-research questions, in early 2024 (the study
quoted at the top of this page). What works
is a check after the model rather than a promise inside it: keep the sources, run `krokai check`, and
file a quotation only when the check confirms it or a person has read the source.

### How do I check whether ChatGPT or Claude invented a quotation in my legal draft?

Put the sources the draft relies on in one folder — `krokai fetch` and `krokai fetch-precedent`
download them from the publisher — and run `krokai check`. A quotation whose words are in none of
your sources comes back `not found`; one that was changed or cut short is named by what happened to
it (`operator`, `truncated condition` and the others above). It works the same whoever wrote the
draft, a model or a person.

### Is there a free AI citation checker for legal documents?

This one: free and open source (MIT), no account, no API key, and it runs on your computer. It
checks the quoted words against the sources you keep. Whether a case exists and is still good law is
a citator's job (Westlaw's KeyCite, Lexis's Shepard's).

### Does it catch fake case citations?

Yes, three ways. Offline, `check` reads every «I&N Dec.» citation against EOIR's own list of
published decisions and names a wrong tribunal, year or name. Opt-in, `check --courtlistener` asks
CourtListener's free citation lookup about every federal reporter citation (`U.S.`, `S. Ct.`, `F.`
to `F.4th`, `F. Supp.`, `F. App'x` …): a citation that names no decision at all — the failure behind
many 2026 sanctions orders for AI-assisted filings — or one that carries another decision's
name gets a red line, and only the citation numbers leave your machine, never the draft's words
(a free CourtListener token; `krokai keys --how`). And `krokai fetch-precedent` keeps a downloaded
decision only if the party, subject and court you name appear in its text, so a case that does not
exist cannot be fetched into your sources, and a quotation attributed to it comes back `not found` —
unless the words are real and come from another decision you have (the
[example below](#example-the-quotation-the-ninth-circuit-sanctioned) is that case).

### I write my EB-2 NIW or EB-1A petition with ChatGPT or Claude. What does this check?

Every quotation of 45 characters or more in the draft — of the USCIS Policy Manual, 8 C.F.R., the INA,
AAO and BIA decisions — against the copy of that source on your disk, with the page each word stands
on; shorter phrases are listed as not examined. Every date, amount and number a sentence marks `[F-012]`,
against the passage of the exhibit it was sliced from. And, criterion by criterion, which evidence slots
a slice holds and which are still empty. It does not judge the petition's merits or whether the evidence
meets the criteria.

### Does my draft leave my computer?

No. The check runs locally. Only the optional second-opinion commands (`krokai review`,
`krokai check --judge`) send text out, to the models you choose, and an outbound gate stops
credentials and personal identifiers first. The opt-in `check --courtlistener` sends the citation
numbers only — never the draft's words — and the opt-in `library --refresh` downloads law from its
publishers and sends nothing of yours. On its own the tool makes one request: a once-a-day version
check that sends nothing about you or your files
([details](#updating-and-what-goes-over-the-network); `KROKAI_UPDATE_CHECK=0` turns it off).

### How is it different from Westlaw Quick Check or BriefCatch RealityCheck?

Both are paid services that check a brief against their own databases: Westlaw's Quick Check compared
the case quotations of an uploaded brief with Westlaw's case text (as its page described it in November
2026), BriefCatch verifies cited cases and federal statutes and flags quotations that do not match the
source. KrokAI Law is free,
runs on your computer and checks the copies you keep — the Policy Manual, regulations and agency
decisions as well as court opinions. More in
[what already exists](#things-that-already-exist-and-how-this-differs).

---

## The problem: hallucinated quotations in legal filings

**Invented quotations look exactly like real ones.** A model was asked to open a federal regulation
and quote it. It opened the right page, attached a correct, working link — and invented the text of
the rule, word for word, in quotation marks. In the author's audit, every "did the AI check its
sources?" check graded that answer clean, because those checks look at whether a page was *fetched*,
not whether the *words* are in it.

> **A citation with a working link does not prove the quotation is real.**
> Only comparing the words with the document does.

**Courts now deal with this every week.** A public database of court decisions about AI-hallucinated
filings counted **2,417** of them on 9 December 2026, 1,608 in the United States; across the whole
database, 631 involve false quotations, and in 981 the filer was a lawyer
([AI Hallucination Cases](https://www.damiencharlotin.com/hallucinations/)).

**The person who signs pays — in immigration too.** In June 2026 the Ninth Circuit fined two attorneys
in an immigration appeal $2,500 each and suspended them from practice before it for six months, for
briefs with "multiple nonexistent cases, misattributed quotations, and gross misrepresentations of
real cases" — and wrote that the discipline "is owed to this repeated failure of candor" about the AI
behind them ([Lnu v. Blanche, No. 24-4790](https://cdn.ca9.uscourts.gov/datastore/opinions/2026/06/03/24-4790.pdf)).
In a precedent decided on 1 October 2026, the Board of Immigration Appeals suspended one of them from
practice before the Board, the Immigration Courts **and the Department of Homeland Security**, which
USCIS is part of, for six months, effective 13 June 2026
([Matter of Sethi, 30 I&N Dec. 112 (BIA 2026)](https://www.justice.gov/eoir/media/1463921/dl)).

**"Is the case real?" is not enough.** The same order: a competent attorney "must do more than prompt
generative AI, check that the citations provided by the AI are real and the subject matter roughly on
point, and call it a day." One of the quotations it sanctioned was a real sentence — from a different
case. Paid research tools are not immune: a study of the AI research tools of LexisNexis and Thomson
Reuters, on legal-research questions in early 2024, found that they "each hallucinate between 17% and
33% of the time"
([Magesh et al.](https://arxiv.org/abs/2405.20362), *Journal of Empirical Legal Studies*, 2025).

**And it is not only the machine.** In the author's audit of already-published work, about half of the
errors this tool was built to catch turned out to be human: a decision quoted under the footnote of a different
decision; a clause dropped from the middle of a quotation; ten quotations marked "verified" that
stopped one comma before the words that limited them (`..., but do not include instances where...`). A tired person at eleven at night makes
these, and neither a spell-checker nor a re-read catches them.

## Example: the quotation the Ninth Circuit sanctioned

The order quotes a sentence the brief attributed to *Kamalthas v. INS*, 251 F.3d 1279, 1284 (9th Cir.
2001) — "An adverse credibility determination is not necessarily a death knell to CAT protection." —
and finds: "This quotation does not appear in Kamalthas." With that opinion in the sources folder
(downloaded by `krokai fetch-precedent`), it takes one command (output shortened):

```text
$ krokai quote "An adverse credibility determination is not necessarily a death knell to CAT protection."
corpus: 2 files, 0.0 MB of text

NOT FOUND
  absent from the corpus, AND the cited source is one you have - so this is the shape a fabrication makes

🔴 NOT FOUND is not the same as INVENTED. Rule these out in order - only what
   survives all of them is a defect in the quotation:
     1. the source was never downloaded - ...
     ...
     6. the quotation was rewritten in OUR file - ...
```

A sentence the opinion really contains:

```text
$ krokai quote "the BIA has plainly overrelied on its prior adverse credibility finding against Kamalthas and failed to consider evidence of the relevant country conditions in the record"
corpus: 2 files, 0.0 MB of text

VERIFIED
  word for word in a file in your sources folder - which is not the same as 'in force today'
  found in: law\251.F3d.1279.99-71081.html
```

`krokai check` does the same for every quotation in every draft at once and writes `REPORT.md` (what
to fix, and what differs) and `READING-LIST.md` (each filed quotation beside its source passage).
The sanctioned sentence is itself real: *Shrestha v. Holder* (9th Cir. 2010) wrote it about Kamalthas,
and the court held that "It makes no difference that the quotation does in fact appear in another
case". If *Shrestha* is in your folder too (the court's slip opinion, `08-74751.pdf`), `check` grades
the sentence `found elsewhere`: «found verbatim in «08-74751.pdf», but the address printed beside it
(kamalthas v. ins) points at 251.F3d.1279.99-71081.html - and the string is NOT there».

---

## What it actually does

**1. Checks the words.** Every quoted passage of 45 characters or more in everything you wrote, against
every source you have downloaded; shorter phrases are listed as not examined. Not "is it roughly right" —
is the string there.

**2. Checks the address.** Finding the words *somewhere* is not the same as finding them *where you
said*. If your document cites one provision and the sentence lives in another, you are told.

**3. Checks what comes next.** The most expensive defect in legal drafting is a quotation that is
exactly right and stops one clause too early. `krokai` reads what follows the quotation in the
source and flags it when the next words are `but`, `unless`, `except`, `provided that`.

**4. Keeps the sources — and fetches them.** A quote bank of everything you have personally opened
and confirmed, and an index of your downloaded law. Because "I could not find it" is only meaningful
if you know whether you ever downloaded it.

`krokai fetch <url>` brings the text down itself, and the one rule it enforces is the reason it
exists: **no language model stands between the server and the file.** Ask an assistant to "fetch this
regulation" and it reaches for a web tool that converts the page and answers a prompt against it
using a small fast model — so what lands on your disk is generated text *about* the page. Check your
quotations against that and the report says `VERIFIED` while the comparison is against a paraphrase.
`krokai` writes the bytes the server sent, unchanged, and reads them later with the same code it
reads everything else with.

Downloads wait in an inbox that is not searched. A host wearing an official name it is not entitled
to is refused outright; a host the tool knows nothing about says so and needs a flag, because a
detector staying quiet is not a recommendation.

**5. Notices when the law changes under you.** Fetch the same provision again and if the bytes differ
`krokai` keeps both editions, writes down what changed, and **re-checks every quotation in your bank
against the new text**. Measured with this tool on 8 CFR 245, the 2024 and 2025 annual editions (the
part has not been amended since): 89 % of sentences unchanged, 69 gone and 69 new — almost all in
§ 245.23, which the 2024 T-visa rule rewrote, replacing *alien* with *noncitizen* in that section. Every
quotation of those sentences taken from the older edition would have started coming back "not found in
your sources", which is exactly what a fabricated quotation looks like.

**6. Asks other models, and distrusts them too.** One model can be confidently, fluently wrong.
`krokai review` sends the same question to several — using the AI subscriptions you already pay
for, no API key needed — and then runs **their** quotations through the same checker as your own.
That last step is the point: a reviewer's answer is input, not evidence.

**7. Stops your client's data leaving.** Before anything is sent anywhere, an outbound gate scans it
for credentials and personal identifiers, reports the kind and the line number, and **never prints
the value**. Secrets have no override.

The gate **refuses to send; it does not silently rewrite your document.** That distinction is
deliberate — a substitution that quietly eats a word damages the thing it was protecting and files
the damage under "working as intended" — and it means the tool tells you what to fix rather than
fixing it behind you.

What it looks for is deliberately partial rather than total: the house number goes and the street
and city stay, because a reviewer who cannot tell which city your client lives in will answer a
more general question than the one you asked. **Surnames are the one part you configure yourself**,
in `surnames` in `casefile.json`: no pattern can tell a surname from a given name, and one that
guesses will cut the wrong word in a document full of judges' and agencies' names. Leave it empty
and the gate says so out loud — it will not report `clean` about a check it never ran.

**8. Makes it automatic.** Optional hooks fire when your AI writes a quotation into a document —
not when you remember to check. This is the part that matters most, and the reason is below.

**9. Checks the argument against the decisions you have already made.** The words in your
quotations can be right, the addresses can be right, and the draft can still rest on a rule the
bank has flagged as *against us* — the classic case, measured verbatim in the sister project:
8 CFR 214.2(f)(8)(i) was in the bank as §Π-13 (against us), and the same filing cited it as
its own affirmative support. `krokai coverage <the draft file>` runs the four checks a string
comparison cannot: **mines** (draft cites a rule the bank marks against us), **unapplied**
(bank has an entry for us the draft never uses), **paraphrase only** (address is cited but the
bank's verbatim quotation is not in the draft — a summary is not a quotation, and an
adjudicator following the pincite finds words that do not match the source), and **entries
missing pieces** (an entry with no application boundary will be cited wider than it permits).
Companion: `krokai library --bank` cross-references the corpus with the bank — files
downloaded and never analysed on one side, bank entries whose source is missing on the other.

**10. Hands you the download command for every missing source.** Naming a `NOT_FOUND` is half
of the answer; the other half is *how to fetch that specific source*, and an assistant that
has to hunt for the URL either invents one or gives up. `krokai library --suggest-fetches`
prints a ready-to-run `krokai fetch <URL>` for every banked entry whose source is not on disk
— for citation kinds whose publisher has a stable request-level URL (U.S. Code, Federal
Register, Public Law, eCFR API, a USCIS Policy Manual chapter, an I&N decision EOIR lists). A
policy memorandum's PDF address cannot be built from its number, so it prints where to find
the link rather than inventing a URL. When a publisher revises a law you already have, `krokai library --refresh`
names which files changed - the publisher's text, not its bytes or its page menu - and `--apply` takes the new
editions in, each with its revision report.
`krokai quote` prints the same command under the `NOT_FOUND` ladder when the citation next to
the quotation names a supported publisher. `SITE-ACCESS.md` in the matter root records which
publishers this environment can reach, updated the first time a fetch fails.

**11. Builds the legal appendix from the bank, with fresh verification.** The one section
of a filing that lists the rules the argument rests on. Traditionally hand-compiled — which
means it is hand-compiled from the bank the drafter *remembers*, not the bank the corpus can
still verify. `krokai appendix` re-runs `check` on every banked entry at build time — in the
file the entry cites (the bank's `On disk` cell, which `bank add` writes; else the current
files of its address), never anywhere the words happen to stand — groups what verifies under
CFR / U.S. Code / INA / Public Law / Federal Register / Policy Manual, and lists everything
that did not verify in a loud `EXCLUDED` section that names the fresh verdict. Silent
exclusion is how a dropped proviso reaches a filing — this section refuses to be silent.
Measured on 8 CFR 245 between its 2024 and 2025 editions: 69 sentences gone, almost all
in § 245.23; every banked quotation of them comes back excluded. An amended rule's old words often survive in another
document — on a 444-file law shelf, one regulation sentence in ten also stands verbatim in a
Federal Register rule or an agency reprint — so such an entry goes to «Not in the cited
source» with both facts: where the words stand, and what the cited file says. The appendix
built yesterday would not notice; this one does, because there is no cache.

**12. Proves the precedent you downloaded is the one you asked for.** An assistant asked to
save the `Matter of Smith` decision saved a different Smith with a different disposition —
same reporter volume, wrong file. The URL, the anchor text and the file name all read fine;
only reading the extracted text catches it. `krokai fetch-precedent <URL> --party X
--subject Y --court Z` downloads the decision AND requires the party, subject and court to
appear in the first 200 KB of extracted text before the file is kept. Any missing token means
the download is deleted from the inbox immediately. No `--force` — the wrong-file failure
has no benign shape.

---

## Why a second opinion, and why it is not a separate download

A single model can produce a fluent, well-sourced, confident answer that is wrong — and you cannot
tell from the answer. Several models fail differently, so their **disagreement** is the signal. That
is the whole reason to ask more than one.

But asking several models is only half of it. Measured on the system this came from:

- one channel produced a quotation, both neighbouring sentences, and a tag claiming it had opened
  the page — and had invented all three;
- two channels returned the **same** pincite with two **different** "verbatim" texts. One was
  quoting the decision; the other was quoting a later decision's paraphrase of it. Filed under the
  first pincite, that is another authority's words under this authority's address;
- five channels agreed with each other, and every one of them had returned the asker's own mistake,
  because a fragment of the expected answer was sitting inside the question.

So the reviewers' answers go through the same checker your own drafts do. **This is the step an
orchestration tool structurally cannot perform** — it has your question and their answers, but not
your corpus.

If you already run a dedicated multi-model tool, `krokai` hands it the same gated brief and
audits everything it brings back. If you do not, the built-in channels run on the subscriptions you
already have. Either way the command works, because a feature that requires installing a second,
differently-named program is a feature most people will never actually have.

---

## The finding that shaped the whole design

An instruction file said, in bold: *check every quotation as it is entered.* It was followed
diligently — and then, in three consecutive working sessions, **the checker ran zero times**, while
those same sessions produced new quotations.

The pattern explains it. Everything worked while the task itself was about checking. The moment the
task became strategy, all of it went quiet.

> **Rules fire by topic, not by rule.**

An instruction is text competing for attention with the job in front of you. When the job *is* the
rule, the rule wins. When the job is something else, it loses — and nobody notices, because a rule
that did not fire leaves no trace.

Measured cost: **16 turns produced quotations of law and banked none.** The worst single turn
produced 65 quotations and banked none of them. Later checking of those 108 quotations found 21 that
were in no source on disk at all.

A hook is executed by the harness, not by the assistant. Topic cannot influence it. That is the
entire argument for the hooks, and it is why this is a tool and not a checklist.

The same measurement has a second half: even when a quotation **is** banked, somebody has to copy
it — and a model produces text rather than copying it. Re-typing six banked quotations by eye
lost two markers of six in the source project. So the bank is written by a gatekeeper,
`krokai bank add`: you give the opening words and the closing words, and the tool slices the text
between them out of the source file — the quotation is never in the arguments, so there is
nowhere to mistype it. The slice is verified *before* the write (one that stops a clause short of
`except as provided…` is refused, with the dropped continuation on screen), the address is checked
against the file, the *what this does NOT prove* boundary is mandatory, and a successful write
ticks the matching queue line itself. Dry-run by default; `--apply` writes.

---

## Updating, and what goes over the network

Installing takes the four lines [at the top](#start-in-a-minute).

### Updating an existing install

One subcommand. From the matter folder or anywhere your `krokai` command works:

```bash
python -m krokai upgrade         # or:  python /path/to/krokai-law/krokai upgrade
```

It detects whether this copy lives under `site-packages` (uses pip), in a git clone (uses git),
or in a copied folder (prints how to re-copy), runs the right tool, refreshes the hooks in the
current matter, and prints what changed. `--dry-run` reports the detected layout and the exact
command it would run without touching anything. In a pip install it names the extras whose libraries are
installed, so a raised floor reaches them; `krokai doctor` names a library below its floor, with the one command.

A pipx or uv tool install is updated through its own manager (`pipx upgrade krokai`, `uv tool upgrade
krokai`); then `upgrade` refreshes the hooks AND the assistant block of the matter it runs in, reads the
new version back from a fresh process, and asks you to re-run `krokai check` - verdicts can change
between versions, and REPORT.md names the version that graded it. On Windows, run it as
`python -m krokai upgrade` in a pip install: pip cannot replace a running `krokai.exe`, so `upgrade`
stops before pip and prints that command.

**What goes over the network.** Quotations are checked offline, against the files on your disk. The one request krokai makes by itself: at most once a day, an anonymous HTTPS GET of `https://pypi.org/simple/krokai/` (the page pip reads to install), to learn whether a newer krokai exists or whether PyPI withdrew yours. It sends nothing about you, the matter or the machine - only a User-Agent naming krokai and its version. It never runs from a hook, never prints to stdout, waits at most 3 s at the end of a command, and announces a release only after it has been on PyPI for 24 hours. Off with `KROKAI_UPDATE_CHECK=0` (or `NO_UPDATE_NOTIFIER`, `DO_NOT_TRACK=1`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`); off in CI and under `selftest`. `krokai doctor` shows its state. It never updates anything: `krokai upgrade` does, when you run it.

**Or hand it to your AI.** Send it the repository link and say *"update this for me"* — the
same [INSTALL-FOR-AI.md](https://github.com/igorsaevets/krokai-law/blob/main/INSTALL-FOR-AI.md#updating-an-existing-install) file has an "Updating"
section written for the assistant.

---

## What you get back

```
verdict                A filed B guides C research
truncated condition          2       0       0
operator                     1       0       1
found elsewhere              1       0       0
not found                    0       1       4
verified                    38      12      61
```

Your own writing is separated by what it costs to be wrong. A loose quotation in a research note is
not the same problem as one in a document that leaves the building, and mixing them corrupts the
number in both directions.

Each finding names the file, the quotation, the source it was found in, and **what specifically
differs** — not "there is a discrepancy" but `not`, or ``the source also has `*` ``, or *the source
continues: "…, but do not include instances where…"*.

**The page, two ways.** A match in a PDF names the page of the file and the page the source prints:
`PDF page 4 of 12, printed page 299` - the number the page shows on a line of its own, accepted only
when the file's numbered pages agree on one sequence (a page that shows none is counted only between
two that do). A Federal Register or Statutes at Large text from GPO is paged by its own page markers
(`printed pages 41300-41301`, `110 STAT. 3009-546`). Where the source proves nothing - no numbers,
two sequences, a page outside the numbered ones - the line says `printed page unknown` and why. It
is the page the file prints: a reprint of the reporter prints the reporter's page, a slip opinion
its own, so compare a pincite with it only when the file is the reporter's print. `check` makes that
comparison itself for I&N Dec. and Federal Register citations whose address names the file the words
were found in: `🔴 PINCITE` on the console and «Pincite and printed page disagree» in REPORT.md when
the words stand on another page than the pincite names - whatever the verdict, VERIFIED included,
outside the `--strict` exit code and inside the filing profile's (fix the pincite; deleting it would only
hide the point's page, and the filing profile reads a deleted pin NOT CHECKED).

**The zone of a decision.** In an I&N Dec. decision `quote` and `check` also name the part the words
stand in: `zone: the opinion`; `zone: the headnote only, not the opinion` - the summary EOIR adds above
the opinion when it publishes the decision (its Policy Manual, Part III, ch. 1.4: «Headnotes are
added»), so a pincite should rest on the opinion's own words; or `zone: a separate opinion only -
«DISSENTING OPINION: …»`, which also makes the quotation `WRONG_SPEAKER`. The parts are read from the
lines the decision prints between them - the first counsel, charge or panel line under the caption, a
dissent's heading - and a decision that prints none is `zone unknown` and why. A file is read as a
decision only by its own head; court opinions are not zoned.

Beside `REPORT.md`, every `check` writes `READING-LIST.md`: each quotation of the filed documents with
the sentence that uses it and the passage of the source around it, flagged ones first. Whether a
verbatim quotation actually *supports* its sentence is a question of reading, so the clean ones carry
no "passed" label - only the plain facts that put a quotation early (a limiter next to the words -
in a list, only in the list's opening words, the quoted item and what follows the last item, never in
a neighbouring item - words left out, no citation beside it).

**Optional: a model reads them first (`check --judge <channel>`).** Off unless you ask for it on the
command line. With an HTTP channel from `channels.json` that has its key and `model` set, `check`
sends one request per draft place of each clean filed quotation - the draft sentence (and the
sentence before it when the quotation stands alone), the quotation, the citation beside it and the
source passage shown in the list; no file name, nothing else of the draft - and puts the quotations
the model doubts (overstated, a condition left out, an exception that covers the sentence's own
facts) first in part 2 of `READING-LIST.md`. That order is all it changes: no verdict, no
`REPORT.md` line, no exit code, and the model's label or reason is never written beside a
quotation, because a label beside a row is advice that people follow. Every request goes through
`gate` with the matter's `surnames` first; a request the gate stops is not sent. A missing key, an
unset model or a failing model leaves the list in its plain order. The console prints what was
sent, what was held, the cost and the time.

### The verdicts, in plain words

| | |
|---|---|
| **verified** | the words are, exactly, in a file **in your sources folder** — read the warning under this table |
| **truncated condition** | 🔴 exact — and the source goes on with the clause that limits it |
| **truncated opening** | 🔴 exact — but a negation stands in front of it that you cut off |
| **operator** | 🔴 a word like *not*, *unless*, *only*, *may*, *shall* differs |
| **found elsewhere** | 🔴 the words exist, but not in the provision you cited |
| **spliced** | 🔴 your ellipsis joins two documents into one sentence |
| **ellipsis hides** | the fragments are all there; what the `…` removed narrows the rule |
| **altered** | the beginning is in the source, the whole is not — the tail changed |
| **partial** | half of it is there — read it |
| **not found** | absent: either not downloaded, or not real |
| **wrong speaker** | verbatim — but the source is quoting a *commenter*, not stating the rule |
| **punctuation** | same words and order, punctuation drifted |
| **typesetting** | your quotation is fine; the copy on disk is damaged |
| **scattered** | every sentence is real; they are not next to each other in the source |
| **assembled** | ellipsis quotation, all fragments in order, nothing material hidden |

> 🔴 **What `verified` does not mean.** It means the words are in a file you put in your sources
> folder. It does not mean the rule is in force, that the file is the current edition, that the
> download completed, or that the site you took it from was the real one. A repealed regulation
> verifies perfectly. So does last year's annual edition, and so does a chapter that lost two of its
> six bullet points on the way to your disk.
>
> This is the tool's own headline defect pointed at itself, and it is not a guess: four independent
> outside reviewers were asked, separately, what this design could not see about itself, and all
> four answered with this — the corpus is a set of downloads whose provenance is **asserted and
> never proven**. Nothing here checks a signature, a publication date, or a chain of custody.
> `krokai library` tells you what you have and when you fetched it. Deciding that it is still the
> law is a lawyer's job, and this tool does not do it.

### The exit code of `check`

What a hook or a CI job reads:

| exit | what it means |
|---|---|
| `0` | the run finished. Without `--strict` or the filing profile this is the code whatever the report holds - read `REPORT.md` |
| `1` | `--strict`: something in tiers A+B needs a human (the summary's «needs a human in tiers A+B»). The filing profile: something to fix (its decision line). Also: no matter here - no `casefile.json` in this folder or above it |
| `2` | nothing was graded: the corpus is empty, the law register exists and cannot be read, or `casefile.json` names a «decision_profile» krokai does not know |
| `3` | `--strict` or the filing profile: a document in tiers A+B could not be read, so nothing in it was checked |
| `4` | `--strict`: quotations in tiers A+B name sources you have not downloaded («NOT CHECKED»). The filing profile also: evidence quotations their exhibits cannot settle (no answer, or only picture pages / an OCR layer) |
| `5` | `--strict-address`: a quotation in tiers A+B has no address that can be checked |

When several hold, 2 stops the run before any verdict; `--strict` and the filing profile return the first
of 1, 3 and 4; `--strict-address` returns 5 only when none of those did.

**Two decisions, one exit code.** Every `check` prints two decisions, and writes them at the head of
`REPORT.md`, in `result.json` and in the record `close` reads: `compat` - the `--strict` codes above - and
`filing`. `check --filing`, or `"decision_profile": "filing"` in `casefile.json`, makes the filing decision
the exit code. It asks an evidence quotation - the words of a letter, an article, a record - of its own
exhibit: held there, it passes; flagged in the exhibit's text, it needs a human (1); no exhibit answered,
or only picture pages or an OCR layer did, it is NOT CHECKED (4). So a deleted exhibit reference or file
never turns a run green. The filing profile also sends to a human (1) a pincite to another page, a
headnote's or a separate opinion's words quoted as the opinion's, a decision EOIR's lists name otherwise,
an unfilled placeholder `close` refuses, and an open marker; a pincite deleted from a bound citation reads
NOT CHECKED. `close --filing` gates on the filing decision the last `check` recorded, as does a plain
`close` after a `check --filing`; a record from an older krokai holds none, and `close` says so.

---

## Things that already exist, and how this differs

Most of these were found by the outside reviewers of this design rather than by its author, which is
the honest way to report prior art; the Westlaw and BriefCatch rows were added on 28 November 2026, the
last three on 9 December 2026. Feature descriptions are from each project's own page; none was tested here.

| | what it does | how this differs |
|---|---|---|
| [eyecite](https://github.com/freelawproject/eyecite) (open source) | *"Find legal citations in any block of text"* | extraction, not verification. Excellent at the step before this one |
| [citereview](https://github.com/kirinccchang/citereview) (open source) | validates citations against CourtListener, Cornell LII, GovInfo | checks the citation **exists**; this checks the **words** against a copy on your disk |
| Clearbrief, ProofBrief, briefcheckr (commercial) | citation checking inside Word, backed by commercial databases | Word-integrated and database-backed; this is a local corpus you control, offline, with no per-seat licence |
| Tracelaw (commercial) | runs several frontier models and cross-validates the findings | the closest to the second-opinion half — but the cross-validation is between models, not against primary text you hold |
| [Westlaw Quick Check Quotation Analysis](https://legal.thomsonreuters.com/en/c/quick-check-quotation-analysis) (commercial) | in November 2026 its page said it *"shows differences such as missing, added, or changed language between case quotes in your uploaded document, and the cited case language on Westlaw Edge"*; by 9 December the address opened Thomson Reuters' Westlaw Advantage page | case law in the vendor's database, on an uploaded document; this checks statutes, regulations, agency guidance and decisions on your own disk, and uploads nothing |
| [BriefCatch RealityCheck](https://www.briefcatch.com/realitycheck) (commercial) | *"verifies cited cases and federal statutes"* and flags *"Quotations that do not match the source text"* | a paid service that checks against the vendor's sources; this compares with the copies you hold, on your own computer |
| [@tryversal/cite](https://www.npmjs.com/package/@tryversal/cite) (open source) | *"Deterministic, AI-free legal citation and quotation verification"*: quotation wording, attribution and pinpoints against the judgment pages you supply, with a zero-upload browser demo | the closest in method; this one adds U.S. regulations, the Policy Manual and agency decisions, the clause right after a quotation, downloads of the law and the audit of second opinions |
| [citefact](https://github.com/hearthresearch/citefact) (open source) | audits a manuscript against the full text of its cited sources: *"citations exist, quotes verbatim, claims supported"* (the last by a language model) | built for manuscripts and bibliographies; this one reads legal citation forms and the parts of a rule a quotation can drop |
| [PelAIkan](https://pelaikan-app.web.app/) | from the author of the AI Hallucination Cases database: *"an automated reference checker that also detects hallucinations"* | a reference checker; this one compares the quoted words, clause by clause, with the copies you keep |

None of them was found to do the combination: **word-for-word checking - after a normalisation that
is written down in [FEATURES.md](https://github.com/igorsaevets/krokai-law/blob/main/FEATURES.md) - against a corpus on your own disk, plus multi-model
second opinions whose quotations are then run through that same check.** Three
independent searches reported no confirmation of one. That is a statement about three searches, not
proof that none exists — if you know of one, please open an issue, because using it would be less
work than maintaining this.

---

## What it does not do, said plainly

- **It does not know whether a rule is still in force.** It compares against the copy on your disk.
  A repealed regulation verifies perfectly.
- **It catches the right words under a pincite to the wrong page only where the page is printed.** A
  published checklist once quoted a decision's editorial headnote while citing the page of the
  opinion, where the sentence reads differently by one word that mattered. Both sentences are
  genuinely in the PDF, so the verdict says *verified*, and always will; beside it, `check` names the
  pincite when the file prints its page numbers (an I&N Dec. reprint, a GPO text's page markers). A
  file that prints none, a section citation and «Id.» stay a human check.
- **It is not a lawyer and gives no advice.** It answers one question: are these words in that
  document.
- **A flag can mean the tool is wrong.** Your downloaded copy of a source may itself be incomplete —
  measured: a scraped agency chapter held four of its six bullet points, so a *correct* quotation of
  the missing text came back flagged. Before you "fix" a document because of a flag, open the live
  page. The order to rule things out is printed with every miss.
- **A short-form citation is not an address.** «Kamalthas, 251 F.3d at 1284» and «Id. at 1284» tie a
  quotation to no file: only a full citation - the party names with a reporter cite, a docket number or a
  Westlaw cite - does. A quotation that stands beside a short form only is graded with no address
  (`NO_NEARBY_CITATION`); `--strict-address` makes that fail.

---

## Also in the box

- **A guard against sending client data to an AI.** 10 detectors for credentials with no override,
  12 for personal identifiers with one. It reports the kind and the line number and **never the
  value** — printing the match to prove the check works would leak it into the transcript, which is
  the same mistake one step earlier.
- **Prompt language that stops a model refusing legal work** — and the measurement showing the
  refusal was about framing, not subject matter. Same six questions, refused as *strategy*, answered
  in full as *source verification*. [FEATURES.md](https://github.com/igorsaevets/krokai-law/blob/main/FEATURES.md#prompts)
- **A line that stopped fabricated quotations in the author's probe:** *a fabricated quotation is
  worse than a refusal.* With it, one model answered "I do not recall the exact wording" in each of
  three runs and named that line as its reason.
- **PDF text sidecars,** because your search tool does not read PDFs and never told you. In one
  library that was 67 files — 35 % of it — invisible to every search, so every "I looked and found
  nothing" about them had been a false negative.
- **A regression harness** that mutates quotations the checker already blessed — inserting a `not`,
  cutting before a proviso, welding two sources — and counts how many it still calls clean. Holes
  found for free instead of in a filing.

---

## Reference

Full function-by-function reference, with the incident behind each one:
**[FEATURES.md](https://github.com/igorsaevets/krokai-law/blob/main/FEATURES.md)**

If the reader is your AI assistant, the working discipline written for it is
**[AGENTS.md](https://github.com/igorsaevets/krokai-law/blob/main/AGENTS.md)** — the same text `krokai agents` prints from any install, clone or pip.

---

## Found a bug? Want a feature? Want to work together?

| what | where |
|---|---|
| something is broken, or a verdict is wrong | [open an issue](https://github.com/igorsaevets/krokai-law/issues) — include the quotation, the source text, the verdict you got and the one you expected |
| an idea, a question, a body of law you want a pack for | [discussions](https://github.com/igorsaevets/krokai-law/discussions) |
| a security problem | [private advisory](https://github.com/igorsaevets/krokai-law/security/advisories/new) — **not** a public issue |
| collaboration, consulting, or just to talk | [LinkedIn](https://www.linkedin.com/in/igorsaevets/) · [Facebook](https://facebook.com/igorsaevets) · [GitHub](https://github.com/igorsaevets) |

**There is deliberately no contact email.** The address on this repository's commits is GitHub's
no-reply relay: it attributes commits correctly and has **no mail exchanger at all**, so mail sent to
it is discarded without a bounce. A reporting channel that silently swallows a bug report is worse
than an absent one. Use the links above.

Maintained by **Igor Saevets** ([@igorsaevets](https://github.com/igorsaevets)), Los Angeles.

Licence: MIT. Nothing here contacts an AI vendor unless you ask it to, and no test needs a key.
