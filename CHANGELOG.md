# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); this project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!-- KROKAI-SELFTEST: DISCUSSES-PLACEHOLDERS - this log quotes the defects it records, and one
     of them is an unreplaced clone-URL placeholder. The self-test's placeholder check honours
     this declaration for a document that declares it, and refuses the declaration outright to
     README.md, README.ru.md, README.zh-CN.md, INSTALL.md and INSTALL-FOR-AI.md - the files a reader copies
     commands out of. Exempting a declared file is auditable; exempting a filename is the
     allowlist mistake that shipped a mangled LICENSE in a sibling project. -->

## [Unreleased]

### Added

- `krokai notice <file>`: a received RFE or NOID read as it prints its response date, its own date, how it was
  served, the forms and the authorities it names, each with its PDF page, and the pages krokai could not read - lines
  to read on the page, never a computed date and never a request item; it writes nothing (exit 1 read, 2 no file,
  3 a file or a page not read). `init` makes `notices/` at the matter root. Details: FEATURES.md, «notice».
- `krokai notice add <file>` takes a received notice into the evidence record and `.krokai/notices.jsonl` (its kind
  as a person states it); `krokai notice declare N1` records its due line, notice date, service line and request
  items as slices of its own text, never a typed date; `krokai notice N1` reads the declared state (exit 0 when
  nothing awaits a person, 4 when its file is gone) and writes `.krokai/notices/N1.json`. One NON-OPERATIVE line
  points at a printed period longer than the rules allow; no date is computed. `krokai notice` alone now lists the
  notices and the files in `notices/` not taken in (exit 2 only when there are none). Details: FEATURES.md, «notice».

- EB-1B: criterion (B), membership in associations in the academic field, holds the evidence slots EB-1A, O-1A and
  EB-2 NIW hold for a membership - the membership's record (the association, the level, the day of admission, whose
  membership it is, how the record came), the admission rules for that level in the edition in force at admission,
  and the association's own profile - in EB-1B's own words and address (6 USCIS-PM F.3(B)(1)), read against the
  guide's two factors (a level of education or years of experience in a particular field; a fee or a subscription).
  EB-1B declares no slot for who judged the admission: its regulation holds no such clause, and a declared slot would
  ask every client for that record; who selects the candidates stays a value of the rules, banked where they print
  it. `facts add --slot membership/membership` works in an EB-1B matter (before, it exited 2), and `petition status
  membership` names what EB-1A's names: an admission after the received day, an invitation or a nomination in place of
  an admission, rules with no edition, of another level or not in force that day, an association with no profile.
  `agents --petition eb1b --criterion membership` prints its own research protocol - what to read and bank, twelve
  questions for the draft (the extraordinary-ability rules carried over, a senior grade or a fellow title taken as
  the test, admission on years in the field, a degree, a fee or a subscription, a university committee or an editorial board offered as an
  association, a funding fellowship offered as a fellow grade, an office offered as membership), none cited by id,
  and when to stop. Intake kit revision 39: the EB-1B questionnaire asks for every association the person belongs or
  belonged to, each level apart; an older questionnaire or request list names the new block as one the kit added
  later (🟡, never the exit code). Measured against main 573949f: every EB-1A, O-1A, EB-2 NIW and O-1B protocol view
  and EB-1B's awards view byte-identical; their questionnaires and request lists differ only in the kit revision on
  their second line.
- EB-1B: criterion (A), major prizes or awards, holds the evidence slots EB-1A and O-1A hold - each award's record
  (what it was given for in the academic field, how it names the person, what was received), its grantor, that year's
  selection (criteria, who could compete, how many received it) and recognition by others, checked for independence -
  in EB-1B's own words and address (6 USCIS-PM F.3(B)(1)). `facts add --slot awards/award` works in an EB-1B matter
  (before, it exited 2), and `petition status awards` and `petition map` name the same lines to read as for EB-1A: an
  award dated after the received day, a fellowship or a grant offered as a win, coverage only from the grantor.
  `agents --petition eb1b --criterion awards` prints its own research protocol - what to read and bank, twelve questions
  for the draft drawn from the AAO's non-precedent EB-1B decisions (an award presented to the employer, open to one
  school's students, a travel or research grant, a presentation, a best paper award shared that year), none cited by
  id, and when to stop. Intake kit revision 38: the EB-1B questionnaire asks for every prize or award that names
  the person; an older questionnaire or request list names the new block as one the kit added later (🟡, never the
  exit code). Measured against main 27eb158: every EB-1A, O-1A, EB-2 NIW and O-1B protocol view byte-identical; their
  questionnaires and request lists differ only in the kit revision on their second line.
- EB-2 NIW: the third prong of Matter of Dhanasar - whether, on balance, waiving the job offer and the labor
  certification benefits the United States (26 I&N Dec. 884, 890-91; 6 USCIS-PM F.5(D)(3)) - holds the records offered
  on it: `prong-3/waiver`, with the factor of the guide a person reads each record under (impracticality, a benefit even
  if U.S. workers are available, urgency, skills beyond the minimum requirements, economic impact, job creation, a STEM
  combination, a shortage of workers, other), what kind of record it is (a labor certification, an ownership or payroll
  record among them), its writer, date, place and what it commits to. `petition status prong-3` sets the first two
  prongs' records at its head, one list each, read-only; names the factors no record is banked under with the addresses
  that read each, and the records read under urgency or a benefit even if U.S. workers are available side by side with
  what each commits to (6 USCIS-PM F.5(D)(5)); names every record banked under a shortage of workers alone (the
  guide's sentence on that evidence by itself), the records read under impracticality beside a labor certification
  banked in the same slot, the places the records name beside the endeavor's own «where», each in its own words, and a
  letter repeating the prong's own words - presence only, never a weighing. `agents --criterion prong-3` prints what to
  read, the passages to bank, ten questions for the draft and when to stop; the client questionnaire asks four questions
  on the prong, the request list for a labor certification an employer filed - never the petition's own Form ETA-9089.
  Before, the view printed «no slots for it yet» beside twelve records of an invented sample.

## [0.37.0] - 2026-12-28

Take this update before the next petition is checked: it reads words pypdf splits inside a PDF whole (a correct
quotation of Matter of Dhanasar read ALTERED), and it holds the evidence of each I-140 criterion in its own slots.
What changes for you, in short:

- 🔴 A pip install, once: 0.36.0's `krokai upgrade` updates krokai and leaves an old pypdf where it is. Afterwards run
  `krokai doctor` - it now names a PDF engine below the floor this krokai declares, with the one command that lifts
  it - or `python -m pip install -U "krokai[all]"`. From 0.37.0 on, `krokai upgrade` hands pip the extras you
  installed, so the next upgrade lifts the engine itself.
- A word pypdf splits is read whole: EOIR's Matter of Dhanasar under pypdf 6.21.4, AAO decisions («indi vidual's»)
  under 7.4.2; on a scanned decision's text layer the real word spaces are kept.
- EB-1A and O-1A: each criterion holds its evidence per item - an award, a membership, a published item, a judging
  act, a contribution, an article, an exhibition, a role, a salary record, a work's commercial figure - and
  `krokai agents --petition eb1a --criterion <id>` prints the criterion's own research protocol.
- EB-2 NIW: the base (the degree, its evaluation, the jobs after it), the six criteria and the first two prongs of
  Matter of Dhanasar hold their evidence and print their protocols.
- The fact check holds a figure's scale and an amount's currency, a figure the slice does not print no longer
  passes, and law words cited to an exhibit are asked of that exhibit.

How to take it: «Upgrading from 0.36.0» at the end of this section - then `check` once in each matter.

### Changed

- **krokai describes itself as what it has become.** The README (with its Russian, Spanish, Chinese and Hindi
  translations), the package summary and the first line of `krokai --help` describe a workspace for a USCIS
  petition written with an AI assistant - every quotation held to the law on your disk, every fact to its
  exhibit, each criterion's evidence slots - not a quotation checker alone; «Coming next» names the I-140
  criteria still to come, the filing day and the steps after filing. No command changed.

### Added

- **EB-2 NIW: the second prong reads its records four ways, and has its research protocol** (26 I&N Dec. 884, 890;
  6 USCIS-PM F.5(D)(3)-(6)). `petition status prong-2` names, each as a line to read with its address: a factor of
  the guide no banked record is read under; a record of success, plan or progress with no part of the person's own
  banked; the records of interest or support side by side in date order with what each commits to (unranked, one with
  no commitment banked named); and a condition clause in a record's own slice - one naming the petition or an
  immigration step apart (a term sheet «subject to the approval of the founder's immigrant petition» printed nothing
  before). `agents --petition eb2-niw --criterion prong-2` prints the prong's block: what to read and bank (Dhanasar
  at 890 and 893, each from its own copy; the guide's (D)(3)-(D)(6); Izummi), ten review questions for the drafter's
  own draft, and when to stop. A record of the person's position now reads its writer-kinds line, and the field line
  its noun, about the person and the record. The map lists the kit lines the three prongs share once.
- **EB-2 NIW: the second prong of Matter of Dhanasar holds the records of the person's position** (26 I&N Dec. 884,
  890; 6 USCIS-PM F.5(D)(3)). `--slot prong-2/position` banks one fact per record offered for the person's position:
  the factor a person reads it under (education, skills and knowledge; a record of success; a plan; progress; interest
  or support; other), what it is about, the person's own part as printed, its writer, the writer's kind and relation,
  its date, what kind of document it is (a degree, a patent or application, a publication, a plan, a report, a letter,
  a contract or order, an investment or term sheet, a grant, an admission to a program, a statement) and what it
  commits to (a contract or order, a stated commitment, non-binding, interest only, not stated) - each a person's
  statement, never an order of strength. `petition status prong-2` sets the first prong's statements of the endeavor
  at its head (date, stage, what, through whom), each record's subject beside casefile «occupation» and «field», and
  names per record a relation that is no independent source, figures resting on the person's own plan or statement, a
  letter repeating the prong's words, a record dated after the received day and a registered letter's words resting
  on its writer - reading lines, never a verdict and never the exit code. Kit revision 35 asks for the records
  (`position-record`). A year followed by a comma is no longer printed as a figure of the person's own document.

- **A criterion's anchor runs the per-record checks a companion runs, and one prong's view may set another prong's
  records at its head.** An anchor slot's `independent` check passed krokai's data check and printed nothing (only a
  companion read it); `echo` (a letter repeating the criterion's own phrases) and `own-figures` (figures in the
  person's own plan or statement) were refused on an anchor. Each now runs on an anchor's own facts, every line naming
  the value as banked - never a verdict. A prong's item may name another prong's anchor and up to five of its
  attributes (`"beside": {"anchor": "prong-1/endeavor", "attrs": [...]}`): `petition status` prints those facts first,
  in date order, read-only - the second prong of Matter of Dhanasar is read against the endeavor the first prong's
  records state (26 I&N Dec. 884, 890). The shipped data uses neither yet: every view reads as before (47 compared,
  byte-identical); EB-2 NIW's second prong takes them in the next build.

- **EB-2 NIW: the first prong of Matter of Dhanasar reads the proposed endeavor.** `facts add --slot prong-1/endeavor`
  banks each record that states the endeavor - what, where, through whom (an employer, the person's own company, self-
  employment), how, its date, what the record is and when it was offered (with the petition, in a response, on appeal);
  `--slot prong-1/impact --for F-n` banks each record offered on its importance with its writer, what the writer is and
  is to the person, the place, the date and who it says stands to gain. `petition status prong-1` sets the statements
  side by side in date order beside casefile.json «occupation» and «field», names two ways of furthering it, a
  statement offered in a response (Matter of Izummi's address), records that name no one gaining beyond a company or
  its clients, figures resting on the person's own plan and a letter repeating the prong's words - reading lines,
  never a verdict. A letter banked here is a candidate of the letters register; `agents --criterion prong-1` prints
  the prong's protocol; Matter of Izummi, 22 I&N Dec. 169 joins the category's law; intake kit revision 34.

- **A prong of Matter of Dhanasar may hold evidence slots and its own research protocol (EB-2 NIW, first step).** A
  prong's own entry in the category data (`prongs.items`) can now carry slots and a protocol block, as a criterion's
  does: `petition status`, `petition map`, `agents --petition eb2-niw --criterion <prong>`, the questionnaire, the
  request list and the data checks read them, asking a prong after the criteria and before comparable evidence. Matter
  of Dhanasar's first prong focuses on the specific endeavor the person proposes (26 I&N Dec. 884, 889) - one thing
  krokai can hold and set side by side; the second and third prongs keep no slots. No prong carries slots in this step,
  so every view reads as before; the first prong's slots come next.
- **Recognition for achievements and contributions (EB-2 NIW, 8 C.F.R. § 204.5(k)(3)(ii)(F)).** Each recognition is
  banked with its giver, the achievement AND the contribution to the industry or field its record names (both needed:
  a record naming an achievement only reads «no contribution banked»), its date (`before-filing`), what the record is
  (`--set doc-kind=award|certificate|appreciation|letter|article|grant-or-fellowship|invitation|other` - a letter is a
  candidate of the letters register, and once registered `rests-on-letter` names it) and the name it prints as the
  recipient (`listed`, beside casefile.json «beneficiary»). A new companion per named giver
  (`--slot recognition/giver --set "source=<giver>"`) keeps what the giver IS (`kind=peers|governmental-entity|
  professional-organization|business-organization|other`) apart from what it is TO THE PERSON (`relation`, the shared
  vocabulary: an employer, a client, the petitioner reads one line in the giver's own words), with its field on the
  criterion's field line. Every line is one to read, never a verdict; the regulation's own words come from your bank.
  The criterion has its own research protocol (`agents --petition eb2-niw --criterion recognition`); the intake kit
  (revision 33) rewords the question and adds the giver's own page to the request list. EB-1A's output is unchanged.

- **Membership in associations, part 2 - what the body is, whose membership it is, and older request lists (EB-2
  NIW, EB-1A, O-1A).** `petition status membership` reads each membership's slice, and each association's own pages
  banked beside it, for the words of another kind of body - a union (its local, its federation, collective
  bargaining), a trade or industry association (member companies), a licensing or registration body, a body open to
  anyone - one line per fact, the attorney's reading; «union» alone is never read as a union (the American Geophysical
  Union). A membership's `member` (the name the record prints as the member, `--set "member=<as printed>"`) is set
  beside casefile.json «beneficiary»: a company's or another name is named, the person's own name is silent, memberships
  with no member banked share one line; a holder «other» is named. A request list made before NIW's membership asked for
  each association's admission rules and its own pages now names those two documents under the membership's line (a
  companion's «joined» kit revision) - never the exit code.
- **EB-2 NIW membership in professional associations, part 1 (8 C.F.R. § 204.5(k)(3)(ii)(E)).** The membership anchor
  takes EB-1A's checks and needed values: `petition status membership` names a membership dated after the petition was
  received and one sliced from a support statement in the letters register. Two companions in EB-1A's and O-1A's
  shape, in NIW's words: the admission rules for that level, in force at admission (what they ask of a member - a
  degree, years of work, a license, dues - and every route to the level, one without a degree too), and the
  association's own account of whom it admits and its field. Their `decides` read 8 C.F.R. § 204.5(k)(2)'s
  profession, never EB-1A's test of the members' achievements; NIW has no review slot. A field line sets each
  association's field beside the matter's (a field line now also reads a companion keyed by name). The client's
  question asks what the association asked to join (intake kit revision 32: reworded). The criterion's own protocol
  has ten questions. EB-1A's and O-1A's output does not change.

- **A salary or remuneration, part 3 - two records of one pay, side by side (EB-2 NIW, EB-1A, O-1A, O-1B arts and
  MPTV).** Two own pay records of one payer (its name as banked, case and the points and commas of «Inc.» folded) for
  periods that overlap, which do not plainly agree - another figure, unit, pay part, basis or currency, or a figure
  krokai does not read - read one line in `petition status`, naming both with their figures as their slices print
  them; which record the figure rests on is the attorney's reading. The AAO's own records: a CPA's monthly salary
  figure for three years beside the yearly income tax statements, a stated yearly salary beside the same year's Form
  W-2. A raise across periods, two records that print the same figure and another payer's record read nothing; never
  the exit code. The amount reader the salary comparison uses now ends a figure at a sentence's comma («$165,000.00,
  starting» read no amount), reads no amount in a notation krokai does not read («R$ 30.000,00» read 30.00) and reads
  a space-grouped «₽ 30 000» once (it also read 30).
- **A salary or remuneration, part 2 - pay through a company the person owns, and currency signs (EB-2 NIW, EB-1A,
  O-1A, O-1B).** An own side whose pay parts include «profit» reads one line in `petition status`: a company's profit,
  dividend or distribution, where the criterion's words speak of pay for services - what the record shows was paid for
  services is the attorney's reading. The support slot takes two new kinds, `ownership` (who owns the paying company,
  who set the pay) and `bank-statement` (the deposits behind an amount); the own-company line names both; the intake kit
  (revision 31) asks for the own company's records and bank statements, with its Russian text; the pay-record question
  asks whether an amount was pay or a share of profit, who set the pay and what shows who owns the payer (reworded at
  revision 31) - one text in all five categories that share these slots. A sign that names ONE currency now reads as its
  code for a fact check and for a salary side's `--currency` alike: «R$» BRL (Lei nº 9.069/1995) and every
  single-country sign of the Unicode 18.0 Currency Symbols chart (₴ UAH, ₸ KZT, ₪ ILS ...); «$», «¥», «₩» and «Rs.» read
  as before. The table and the reader of a marker moved into a new primitive module, `krokai/money.py`, so the salary
  module reads them without an import cycle.

- **EB-2 NIW, criterion (D), part 1 - the pay's work beside the area claimed, an offer of later pay, the criterion's
  spelling.** `petition status salary` sets each own pay record's occupation as banked (`--occupation`), its payer and
  its SOC or occupation code beside casefile.json «occupation» and «field» and the questionnaire's answers - values
  only, krokai compares none of them. An own pay record banked `--prospective`, or of kind `offer`, reads one line:
  (D) speaks of pay the person has commanded; whether your copy of the category's guide (6 USCIS-PM F.5) speaks of an
  offer, as EB-1A's guide and O-1's rule do, is the attorney's reading - EB-1A's high salary stays silent, and no
  comparison names an offer. `agents --petition eb2-niw --criterion salary` asks whether each quotation keeps the
  spelling the regulation prints («renumeration»: a corrected word reads ALTERED, a [sic] VERIFIED), how a salary
  site's printout was compiled, and whether the pay was for work in the area of exceptional ability claimed.
- **EB-2 NIW, criterion (C), part 3 - who the issuer is, the criterion's own protocol, the question asked of every
  license.** A license's issuer gets a companion slot of its own, one per named body (`--slot license/issuer --set
  "issuer=<as its license names it>"`): what it states about itself (needed), the law, rule, charter or accreditation
  it acts under, and what it asks before it issues (education, experience, an examination) - each as printed, shown
  by the issuer's own pages, a new document of the intake kit (revision 30); `petition status license` names each
  issuer with nothing banked and asks the client for its pages. `agents --petition eb2-niw --criterion license` prints
  the criterion's own protocol - ten questions - and step two's protocol a line on a license everyone in the field
  holds. The client's question now asks every license, certification, registration or permit, whatever the country,
  in the person's own name or a business's, and says to answer when the occupation has none; a questionnaire made
  before revision 30 reads it as reworded. The request list names the license, the issuer's record and the issuer's
  pages on the license line. Lines to read, never a verdict, never the exit code.
- **EB-2 NIW, criterion (C), part 2 - whose license, the document's own words, one document for two criteria, the
  occupation beside each license.** A license takes a new key `holder` (the person or business it names as holding
  it, as printed), set beside casefile.json «beneficiary»: a business or another person, and a business named after
  the person, read one line each; licenses with no holder share one line. A slice holding the words of another kind of
  document - a course or training, a business («operate a business»), a permit, a card or pass, an access
  authorization (a closed word table, English only) - reads one lead per fact. A diploma or degree banked as an
  academic record or the base's degree and as a license (one fact, or two facts of one slice) reads one line in both
  statuses naming each criterion, with no advice to bank it once. Each license's name stands beside casefile.json
  «occupation» and «field» and the client's answers - values only. Lines to read, never a verdict, never the exit code.
- **EB-2 NIW, criterion (C), part 1 - a license's dates beside the received day, the issuer's record of a license,
  one license banked twice.** `petition status license` dates each license or certification against casefile.json
  «filed» (8 C.F.R. § 103.2(b)(1)): one issued after that day is named, and a new key `expiry` (the last day of
  validity as printed, a month read to its last day) wholly before that day reads one line naming the issuer's record
  banked for it, or the command that banks one. The issuer's own record - its online lookup kept with `krokai
  capture`, a verification letter, a certificate of good standing, a renewal among them - is a companion of each
  license (`--slot license/record --for F-n`: date, status as printed, expiry, language), dated the same way; the
  kit's document `license-issuer-record` (intake kit revision 29; a request list made before names it). Two licenses
  of one issuer and one name read one lead in the license's words (one license in two documents? its record is its
  companion). A list to read, never a verdict on validity, never the exit code.
- **EB-2 NIW, criterion (B), part 3 - one employer's letter is named once on the request list, with one description.**
  The work section's «Letter from the employer» line and the NIW base's and ten years' criterion lines ask for one
  letter: the kit's `experience-letter` is declared `same_as` employer-letter (`intake kit` data, checked), and an
  EMPTY line of that group names the files each other line of it links - earlier or later in the file - instead of
  asking the client or the team again; the look line names a file the group's lines hold as «one document, read for
  each line that asks it». krokai links no file itself. The employer letter's form now holds what the criterion's
  letter asks - the writer's name, address and title, the job title, the dates, the hours a week and whether it was
  full-time or part-time, the duties (8 C.F.R. § 204.5(g)(1)) - in English and Russian; a list made before keeps its
  words. Never what USCIS requires, never the exit code.
- **EB-2 NIW, criterion (B), part 2 - each job's title beside the matter's occupation; one letter read for two
  questions; the client's answers on an owned company or a missing letter; the question points at the work section.**
  `petition status experience` sets each banked job's title and employer beside casefile.json «occupation» / «field»
  and the client's answers - values only, «the occupation» the criterion's words name (data keys `field_line`,
  `field_names`). A job's letter banked in both job slots, or one slice banked twice across them, reads one line in
  both statuses naming 8 C.F.R. § 204.5(k)(3)(i)(B) and (k)(3)(ii)(B) - each question its own. The work section's
  answers on a company the person owned, or an employer that cannot write a letter, stand once under the criterion as
  the client's words beside (g)(1)'s other documentation (a bare no reads nothing). The criterion's question no longer
  asks the same jobs again or which are «in your field» (intake kit revision 28; an older questionnaire names the
  block 🟡). Never a relation judged, a count toward ten years or the exit code.

- **EB-2 NIW, criterion (B) - each job of the ten years read as the base reads a job; the writer of each letter; its
  own research protocol.** `petition status experience` names a job whose fact rests on the client's own statement, a
  job with no schedule or time basis or no duties (8 C.F.R. § 204.5(g)(1)), two periods that overlap, a period that
  runs past the day the petition was received (read as work after that day), and a schedule banked with no time basis.
  A job takes `--set time-basis=full-time|part-time` as its letter prints it - looked for in the slice, never read
  out of the schedule's words; a part-time job is named beside (k)(3)(ii)(B). Each job's letter is set beside the
  letters register: no register line names the writer (g)(1) asks for and a ready `krokai letters add` (the kind left
  to the person), another kind or an exclusion is named, an unreadable register is named once. `agents --petition
  eb2-niw --criterion experience` prints the criterion's reading list, passages to bank, ten questions and when to
  stop; step two gains a line on the years themselves. Lines to read - never a sum of years, a length or an exit code.

- **EB-2 NIW, criterion (A) - each award's field beside the field the petition claims; its own research protocol.**
  `petition status academic-record` sets each award's field, as banked (or «no field banked»), beside casefile.json
  «occupation» and «field» and the client's «occupation» and «field-of-endeavor» answers - values only: which of them
  is the area of exceptional ability, and each award's tie to it, is the attorney's reading (the AAO read that area
  once as the proposed endeavor's field). `agents --petition eb2-niw --criterion academic-record` prints the
  criterion's own reading list, passages to bank, ten questions (a provider of courses, what an accreditor accredits,
  a certifying body's certificate, a document in place of the award ...) each asking how the AAO's decisions read it,
  and its stop rule; step two asks of one diploma read for the base and for (A). An empty academic-record request line
  names the file the degree's line links in place of asking the client again (krokai links no file itself), and a file
  under both lines reads as one document read for two questions. `questionnaire` names a block whose question the kit
  reworded after the file was made (🟡 - `make --update` keeps the file's lines); never the exit code.
- **EB-2 NIW, criterion (A) - one diploma, one fact; the transcript and the institution beside the award.** One
  diploma used for the advanced degree and for the official academic record (8 C.F.R. § 204.5(k)(3)(i)(A) and
  (ii)(A)) read as two unrelated facts under two date keys, its transcript as a second award, and nothing held what the
  AAO turned on - whether the provider of a certificate is an institution of learning. The base degree's date key is
  now `date`, the key the academic record reads (one fact in both slots: `--slot
  base/degree,academic-record/credential`); `petition status` names two facts banked from one slice of one exhibit, one
  in each slot, and two credentials of one institution and one award name; the credential is dated against the
  received day (8 C.F.R. § 103.2(b)(1)); `academic-record/transcript` (per award) and `academic-record/institution`
  (per institution: what it states about itself, who recognizes or accredits it, as printed) are companions whose
  empty slots read «nothing is banked» - whether a body is an institution of learning stays the attorney's. The
  client's question asks every award, whatever its field; kit revision 27 names the institution's own pages.
- **EB-2 NIW: the degree's provisional certificate, banked from its own copy.** On the bachelor-plus-five-years route
  the date on a provisional certificate can decide whether a job that starts before the degree's conferral counts
  (6 USCIS-PM F.5(A)(2) footnote 8; Matter of O-A-, Inc., Adopted Decision 2017-03), yet krokai could bank it only as
  an attribute of the degree, sliced from the degree certificate that does not print it - «rests on your word» on every
  such matter. `facts add --slot base/provisional --for F-n` now banks the certificate or results notice as a companion
  of its degree: the job lines and the degree's date lines read its date and name it, a degree attribute that differs
  reads one 🟡 line naming both, and the attribute's own line names the command. A degree with no provisional date and
  no job before its conferral is not asked, and nothing is asked off the route. The request list names the document
  (intake kit revision 26); no exit code moves.
- **EB-2 NIW: comparable evidence takes its slots; the questionnaire asks a job's hours, ownership and a missing
  letter; the statute's definition of a profession.** NIW's comparable evidence (8 C.F.R. § 204.5(k)(3)(iii)) was a
  bare label: `facts add --slot comparable/substitute` read «krokai's data has no slots for comparable yet». It now holds
  EB-1A's two slots in the same shape - the evidence offered in place of one of the six criteria, and why that criterion
  does not readily apply - with its own protocol from 6 USCIS-PM F.5(B)(2); a substitute beside its criterion's own
  banked evidence is one 🟡 lead, and the count line names it, never counted. The intake kit (revision 25) asks each
  job's hours, whether the person owned the company and why an employer gives no letter, and any evaluation already
  made of a degree - optional, 🟡 on an older questionnaire. The base names 8 U.S.C. § 1101(a)(32), to be banked from
  the statute's own copy (the Policy Manual's footnote misprints one of its words); no exit code moves.
- **EB-2 NIW: the source on the occupation's entry requirement, and the sections that cite an evaluation.** A
  published description of the occupation (an Occupational Outlook page) had no slot: the base's one anchor is the
  degree, so a companion would have been asked once per degree. A companion may now be bound to nothing (`"per":
  "matter"` in the category data) - asked once in the matter, banked with no `--for`; the base's «entry» holds the
  source's occupation and its requirement as printed, and `petition status base` sets them beside casefile.json
  «occupation», the questionnaire's answers and the regulation's address (8 C.F.R. § 204.5(k)(2)). A source's
  «typically need» is the printed word, never a verdict. The base view also names each section whose text cites the
  credential evaluation - its fact, a fact sliced from its exhibit, or the exhibit's id - beside 6 USCIS-PM E.9. The
  intake kit (revision 24) gains the source's document; no exit code moves.
- **EB-2 NIW: the base asked on its declared route, and the occupation beside the field.** A base section that
  declared the degree route (8 C.F.R. § 204.5(k)(3)(i)(A)) was still asked for every job after the degree - the five
  years are (k)(3)(i)(B)'s - and one declaring exceptional ability alone was asked for the degree. A base slot now names
  the routes it is asked on («routes» in the category data): off those routes `petition status base` and the map print
  «not asked» with the routes declared, and ask the client nothing; with no route declared everything is asked as
  before. casefile.json takes «occupation» beside «field» - the team's statement, never computed - and `petition status
  base` sets it beside «field», the questionnaire's «occupation», «field-of-endeavor» and «plans-endeavor» answers (each
  with its line) and the titles of the jobs banked in the base. krokai compares none of them; whether the occupation is
  a profession (8 C.F.R. § 204.5(k)(2), 6 USCIS-PM F.5(D)(1)) is the attorney's.
- **EB-2 NIW: the base's dates beside the day the petition was received.** A degree certificate dated after that day
  read only «whether it counts is the attorney's reading», and a provisional certificate's date was never set beside
  the day. `petition status base` now names a degree conferred after the received day whose provisional certificate is
  dated on or before it - with 6 USCIS-PM F.5's footnote 8: whether every requirement was complete by the provisional
  date is a case-specific analysis - and a provisional date after the day, or one the day falls within. A job that
  starts after the day, or whose period holds it, is named as work after that day; it used to read «a later document
  may record earlier facts», words written for a document's own date. The base's protocol asks whether the degree and
  each month the draft counts stand by that day. Never whether the degree was complete or a month counts.
- **EB-2 NIW: the base holds the degree, its evaluation and the jobs after it.** `petition status base` read «krokai's
  data has no slots for it yet». The base now has evidence slots: `--slot base/degree` (the institution, the degree,
  its conferral date and any provisional certificate's date, the field, the programme's length as the school prints
  it), and, bound to that degree with `--for`, `base/evaluation` (who made it, the U.S. degree it names, and whether it
  rests on one credential, several, or education and experience together) and `base/position` (the shape of
  experience/position, which gains `duties`, so one letter is banked for both). `status base` and `petition map` set
  them side by side and name, from dates and folders only, five things: an evaluation joining several credentials
  (6 USCIS-PM F.5(A)(2), E.9); a job starting before the conferral date, with F.5's footnote on a provisional
  certificate when it starts after that date; a job resting on the client's own statement; no schedule or no duties
  banked; two overlapping periods. It never sums years and never says whether the experience is progressive.
  `agents --criterion base` prints the base's own protocol. The questionnaire and the request list ask about the degree
  first, with a new kit document: a credential evaluation (kit revision 23).
- **EB-2 NIW: the base section declares its route, and the criteria count says which route it belongs to.** The base
  turns on which of the three routes of 8 C.F.R. § 204.5(k)(3) the letter argues, yet no block said which and the
  count read the same on a degree route as on exceptional ability. `petition choose base --route degree |
  bachelor-five-years | exceptional-ability` writes the route into the base section's block (twice: argued in the
  alternative); a route outside the category's list, or given with another criterion, is refused and nothing is
  written. `petition status` names the declared route on the base row, or «no route declared» with a 🟡 and the
  command; `status base` lists the routes with their addresses; a route on a section that argues no base is 🔴. With
  routes declared and exceptional ability not among them, the count line says it is only for that route, «which no base
  section declares», and names no step two. eb2-niw gains its step two - «Step two: final merits», 6 USCIS-PM
  F.5(B)(2), with its own reading list and review lines (`agents --petition eb2-niw --criterion final-merits`, `petition
  status final-merits`) - asked only on the exceptional-ability route. The base now also reads 6 USCIS-PM F.5(A)(2),
  F.5(D)(1) (moved out of «standard») and E.9, a source the category fetches; F.5(A)(1), (B)(1) and (D)(4) carry their
  live titles. The route is the drafter's statement, never krokai's reading. (K440c)
- **Step two lists the years and the evidence no section declares; the field of endeavor is asked and stated.** The
  final merits weigh acclaim kept up over time with no fixed time frame, yet nothing set an argued criterion's years
  side by side. `petition status final-merits` now lists, per criterion argued, the years its anchor facts hold (a
  date, a period or since..until, as banked), the years between its first and last with no dated item, the undated
  ones, all criteria together and the received day (casefile.json «filed») - never a window or a word on what a gap
  means; then the exhibits on disk and the banked facts no section's block declares, an exhibit a section's text cites
  named so. The questionnaire asks the field of endeavor and the occupation in the client's own words (kit revision 22;
  an older file reads them as asked later); casefile.json «field» holds the team's statement and `agents --petition`,
  run inside the matter, prints it in the «Field drift» line. (K439z4)
- **Comparable evidence (EB-1A, O-1A): slots, its own research protocol, and O-1A's totality step.** Evidence offered
  where a criterion does not readily apply to the occupation printed only its address. It is now banked in
  `--slot comparable/substitute` with `--set "for-criterion=<id>"` - one of the category's criterion ids, never the
  one-time award or another category's (`facts add` refuses them) - its occupation and date, and the statement of why
  that criterion does not fit in `comparable/why --for F-n`. `petition status comparable` names a substitute whose
  criterion's own slot holds facts too (read both), one sliced from a registered letter, an empty why; the count line
  names the comparable evidence offered for each criterion, not counted. EB-1A's block reads 6 USCIS-PM F.2(B)(1);
  O-1A's comparable evidence and totality step read 2 USCIS-PM M.4 in its own words. The questionnaire asks it once,
  last; the request list names its two documents (kit revision 21). (K439z3b)
- **EB-1A step two (the final merits): its own research protocol; two more questions in every generic list.**
  `agents --petition eb1a --criterion final-merits` printed only the generic list - no word of what the guide asks at
  the step where the whole record is weighed. Its block now lives on `final_merits`'s first entry (comparable
  evidence's will, the same way): the guide's sections to read, the passages of 6 USCIS-PM F.2 to bank and
  questions of its own (the count as the conclusion, the significance not explained, acclaim over time, whose
  standing, judging at this step, the guide's examples read as a list, evidence outside the criteria, a standing claim
  on a letter). Every category's list also asks whether a federal district court's decision is cited as if it bound
  USCIS, and whether a criterion's paragraph was copied from an AAO decision (one printed (h)(3)(x) for the salary
  criterion); original-contributions leaves the employer-only line out. `petition status`'s count line names step two
  after the count (EB-2 NIW prints nothing). (K439z2)

- **EB-1A commercial success: a work's figure, the person's part and a comparison, with the criterion's own research
  protocol.** Criterion (x) holds evidence slots: `facts add ... --slot commercial-success/record` banks a work's
  figure with what it counts (box office, tickets, attendance, units, sales revenue, streams, views, a certification,
  a chart place, ratings, the person's own receipts), whose figure it is, its period and territory and who reported
  it; `--slot commercial-success/part --set work=...` the record of the person's part; `--slot
  commercial-success/comparator --for F-n` a record setting the figure beside others'. `petition status` names a
  slice of several measures, one work banked more than once, a comparison of another measure, period, territory or
  currency (as printed, never converted), a production's or a group's figure, a figure the person or a party to the
  work reported and a figure after the received day; `check` names a «worldwide» sentence part over a record of a
  narrower territory. `agents --petition eb1a --criterion commercial-success` prints the guide's passages to bank,
  the mistakes the AAO decisions turn on and leaves the employer-only line out. The intake kit (revision 20) asks for
  the records. Lines to read - never a verdict, never the exit code.
- **EB-1A and its twins' high salary, part 2: the own pay's record.** An own side is banked WITH its record in one
  `facts add --side own ... --slot high-salary/pay-record --set kind=... --set payer=... --set date=...` (EB-2:
  `salary/pay-record`): which document it is (offer, contract, pay statement, tax form or return, payroll, letter,
  the person's own statement ...), who paid (as stated: employer, client, own company), the name it pays. `petition
  status` and `check` name a record dated after the received day (asking what it shows of the pay before it), a
  figure resting on the person's own words or a letter, pay from a company the person owns, a record paying another
  name, and an own side banked with no record; a bonus plan, an hours record, a share valuation or a pay-band reason
  banks as `high-salary/support --for F-n`. A benchmark never takes a slot. The intake kit (revision 19) asks who
  paid, for what, how often and which records show it, and the request list asks for the pay records; each salary
  criterion carries a research protocol from its own guide (EB-2's names the sentence F.5 prints on the criterion);
  `agents` prints the sources block first and the slots after it; a SOC group (a code ending in 0) beside a code
  inside it reads «a group and a code inside it». Both O-1B categories (arts, MPTV) hold the same two slots, beside
  their guide's O-1B part (2 USCIS-PM M.4(D)(2)); AGENTS.md and FEATURES say how to bank the record.
- **EB-1A and its twins' high salary, part 1: the salary comparison names what it did not see, and each category
  reads its own guide.** An own pay that no sentence sets beside a banked benchmark is listed - cited alone (its file
  and line) or banked and cited nowhere - in the console, REPORT.md «Salary comparisons» and `petition status`
  (sample: a stock grant cited alone printed nothing). Named per comparison: a slice that says «total» on a side
  declared as parts («Total compensation (salary, bonus, RSU vest)» held a declared base), a slice that says «year to
  date», two sides sliced from one exhibit, an own slice printing several amounts beside the one the sentence states
  (a W-2's Box 1 and Box 5); a benchmark of source kind employer, contract or pay-record reads «named»; the place
  row's «differ» says only the names are compared. Each salary criterion carries `guide` (EB-1A 6 USCIS-PM F.2, O-1
  2 USCIS-PM M.4, EB-2 6 USCIS-PM F.5; `petitions.problems` asks for it and, with the packs, that its category fetches
  it): the dry runs slice that guide's sentence, place's from the sentence on «geographical or position-appropriate
  compensation surveys» (F.2 and M.4); `aao find` only where the AAO index holds the category. Fixed: no line says a
  guide «lists no ... consideration» (krokai holds no search words for it, and says so); equal titles with no code
  read «not stated», not «same»; «C$», «A$» and «Canadian dollars» no longer hold USD; the console reads «N
  comparison(s) in M sentence(s)» (it counted pairs as sentences). Never a verdict, never the exit code.
- **EB-1A leading or critical role and O-1A critical role, part 2: one role banked twice, the role's unit, the name
  printed, each criterion's own research protocol.** Two roles whose organization names fold to one (case,
  punctuation and a company suffix - Inc., LLC, Ltd., GmbH, Corp., ООО - aside) and whose dates overlap are one 🟡 lead
  per pair (one role from two records or under two spellings, or two roles held at once - never merged; a role with no
  start pairs on the name alone). A role's unit that no reputation fact of its organization speaks of is named, beside
  the units they do name. The name a role's record prints is set beside casefile.json «beneficiary» in a role's words
  (beside other names, by an initial only, in another script, not at all, not banked) - a display's credit keeps its
  own words. `agents --petition eb1a --criterion leading-role` and O-1A's `critical-role` print their own reads,
  passages to bank and mistakes (one role twice, a title without duties, the unit or the whole organization, the
  organization's own words, a role begun after filing, a letter's writer and duties, a role not on the client data card
  ...) and leave the generic «Impact inside the employer only» out: a criterion's `protocol` block may now carry
  `leave_out` (the generic lines' keys), and the printout names what it left out.
- **EB-1A leading or critical role and O-1A critical role, part 1: the role's start and end, its other records,
  what others say of the organization.** The role anchor holds the organization, the unit it was for, the title, the
  name as the record prints it, since (needed) and until - an ongoing role is banked with no until, and a role begun
  after the petition's received day is named. A new companion per role holds each other record (its kind, who issued
  it, what it shows) with reading lines for an offer, the person's own words, a record the person signed, a title with
  no duties and a record from a colleague or a partner; a letter repeating the guide's words is named. The reputation
  companion now holds its kind, source, relation and unit, reads an organization's own pages as not an independent
  measure, and its gatherer points outside the organization - the shipped slot sent agents to the organization's own
  pages and an «About us» page took the organization off the review list. A role banked with the old «period» is read
  as since / until and named, never dropped. The echo line names its own criterion's anchor. Intake kit revision 18:
  the role and organization questions, the organization's own dated letter, another record of the role, a translation.

- **EB-1A exhibitions, part 2: the credit beside the beneficiary, a web display not captured, one show twice, the
  protocol.** `petition status exhibitions` sets each display's printed credit beside casefile.json «beneficiary» (check
  `listed`, now on an author or a credit): silent when the credit names the person whole and alone; a 🟡 line when it
  names the person beside other names (a team, a studio and its lead, co-creators), only by an initial, in another
  script, not at all (a company's or a studio's name) or no credit is banked. An online showcase or a venue's own web
  page whose file has no `krokai capture` line is named (check `captured`, now keyed on a web value of the anchor's
  vocabularies; a run is never compared with the page's own dates). Two displays whose venues fold to one and whose runs
  overlap, or whose works fold to one, are one lead (new check `same-show`). `agents --petition eb1a --criterion
  exhibitions` prints the criterion's own reads, passages to bank, mistakes to look for and when to stop. Each
  line is 🟡, never a verdict or the exit code; scholarly articles' and published material's lines are unchanged.
- **EB-1A exhibitions, part 1: the display as printed, the venue's own description, another record of each display.**
  The anchor `exhibitions/exhibition` holds the venue, its run (`date` is a period now: one day, or
  «2022-03-03..2022-04-15» - an old one-day bank reads as before), the work's own title, the credit printed beside it,
  the occasion (`kind`: exhibition, art-fair, festival-or-biennale, screening, performance, online-showcase,
  collection-display, trade-fair, conference-or-talk, retail-or-hospitality) and what the record is (`record`:
  catalogue, checklist, program, venue-page, press-release, invitation, acceptance, venue-letter, review,
  installation-view, collection-record, loan-or-sale, space-contract, own-list). `petition status exhibitions` names an
  invitation, an acceptance, a press release, a collection record, a review, a sale or a loan, a paid space, the
  client's own list, a trade fair, a talk or a shop by a reading line, and a run after or around the received day. A
  run printed «March 3 - April 15, 2022» (or three other English forms) reads as said; a description's period must
  cover the whole run. New companions: «The venue's own description» (`exhibitions/profile`, one per venue) and
  «Another record of the display» (`exhibitions/record`; relation `organizer` is new). The intake kit's revision 17
  relabels the exhibition record and adds a translation, dated installation views, the venue's confirmation, the call
  and its terms, and the venue's own pages. Each line is 🟡, never a verdict or the exit code.
- **EB-1A and O-1A scholarly articles, part 2: the person among the authors, the documents, the research protocol.**
  `petition status scholarly-articles` sets each article's banked author beside casefile.json «beneficiary» (check
  `listed`, the other way round from published material's byline): silent on a whole match, a 🟡 line when a word
  matches only as its initial («A. Sample»), the name stands in another script, no word of it stands there or no author
  is banked - each naming a name-link record. The intake kit's revision 16 adds (vi)'s own documents: every page of the
  article, a translation of the whole article, the publisher's page for it (where it appeared, and any notice of a
  correction, an expression of concern, a retraction or a withdrawal), a name-link record, and the publication's own
  pages, which replace judging's document on the venue's description. `krokai requests` tells a list made before a kit
  revision which documents the kit added to its lines since (🟡, never the exit code). `agents --petition eb1a|o1a
  --criterion scholarly-articles` prints the criterion's own reads, passages to bank, mistakes (thirteen for EB-1A,
  fourteen for O-1A) and stop rule in each guide's words.
- **EB-1A and O-1A scholarly articles: the piece's kind and where it stands, and the publication's own description.**
  The anchor `scholarly-articles/article` takes `kind` (research, review, proceedings, chapter, book, column,
  commentary, blog-post, preprint, abstract, talk, thesis, report, other) and `status` (published, in-press,
  submitted, presented, corrected, expression-of-concern, retracted, withdrawn, unstated), and its checks
  before-filing, rests-on-letter and same-text: `petition status scholarly-articles` names a piece out after the
  petition's received day, and a preprint, a column, a retraction, an in-press piece or a proceedings paper by a
  reading line. A new companion «The publication's own description» (`scholarly-articles/profile`, one per venue)
  holds its kind, publisher, ties to the person, whom it serves, how it decides what to print and the period its page
  describes - a page later than the articles reads «today's page for an earlier date?». The audience is not asked for
  a venue whose every piece is of a kind that does not take the circulation route (`not_for` now works on a companion
  keyed by name too). The questions ask for every piece, every date and the name exactly as printed. A matter banked
  before is told what its articles lack; each line is 🟡, never a verdict or the exit code.
- **EB-1A and O-1A original contributions: a count about the work, and the criterion's own research protocol.** A new
  companion «A count about the work» (`original-contributions/count`, per contribution) records a citation, download
  or user figure as its record prints it: `value`, `scope` (work, all-works, venue, other), `provider`, `self`
  (self-citations excluded, shown, not-stated, or not-citations for a download or user count), `against` (what it is
  set beside) and `date`. `petition status original-contributions` names a figure of all the person's works or of the
  venue, self-citations not stated and a count set beside nothing («compared»); a patent, a method or a product is not
  asked for a count; a contribution whose records of use are letters is no longer told «no document made apart from
  the petition» when a count is banked for it. `agents --petition eb1a|o1a --criterion original-contributions` prints
  the criterion's reading list, passages to bank, mistakes and stop rule in each guide's words. Intake kit revision 15:
  contribution-count, a criterion document with its Russian words. A fact banked before keeps listing; each line is
  🟡, never a verdict or the exit code.
- **EB-1A and O-1A original contributions: the work, the person's part, and who issued each record of it.** The
  anchor («The contribution») records the work's `kind` (paper, patent, patent-pending, software, dataset, method ...),
  its `date`, the person's `part` as the record prints it, its `holder` and `field`; the companion («A record of its
  use or reception», per contribution) records each document's `issuer`, `relation` (new: co-author, client, licensee,
  funder), the `use` it prints and any figure (`scale`). `petition status original-contributions` names a document
  dated after the received day with the contribution it is banked for («a later document may record earlier facts»),
  each issuer that is not independent, a contribution whose records are all letters, a letter holding the criterion's
  own words, and a line to read for a license, internal use, a press release, a grant for work to come, citations
  and a journal's standing. A fact banked before keeps listing and is told the values it lacks. Each line is 🟡,
  never a verdict or the exit code.
- **EB-1A and O-1A judging: the body's own description, and the criterion's own research protocol.** A new companion
  «The body's own description» (`judging/profile`, keyed by the act's body: field, whom it serves, how it chooses its
  reviewers or judges, the period its page describes) is set beside every act of that body; a page for a later year
  than an act reads «today's page for an earlier act?», one for another year is named too - in a description's words,
  never a figure's. `agents --petition eb1a|o1a --criterion judging` prints judging's own reading list, passages to
  bank (EB-1A F.2's step-one and step-two sentences; O-1A none - M.4 holds none), mistakes and stop rule. Kit revision
  14: the document `judging-body`, with its Russian words.
- **EB-1A and O-1A judging is held per act, with what its record records.** The judging anchor («A record of
  judging») records the act's `kind`, its `record` (completed, invited, agreed, listed, appointed, total,
  own-statement, other) and `whose` work, the role only as printed; `petition status judging` prints a line to read
  for an invitation or a seat banked as the act, a total, students' or the person's own staff's work, an admission or
  hiring role, and names an act dated after filing or sliced from a registered letter. The invitation companion is
  not asked where the act's record is the invitation, an appointment or a total (new companion key `not_for`). Kit
  revision 13. An older bank keeps working and is told it holds no kind / record.
- **`agents --petition eb1a|o1a --criterion published-material` prints the criterion's own research protocol.** What
  its research reads beyond its address, the guide's own sentences to bank one by one (EB-1A F.2's on the employer and
  on marketing materials, O-1A M.4's on a brief citation), the mistakes to look for and when to stop. Every
  printout now names 8 C.F.R. § 103.2(b)(3) (translations) beside § 103.2(b)(1); «Comparator mismatch» is worded for
  any figure, a salary one case; the AAO step says the index lacks months inside its span, and `aao find` names every
  stretch with no row.
- **`petition status` names leads beside EB-1A's and O-1A's published items, and a translation's scope.** An item
  whose byline is the beneficiary's name (initials too), two items whose texts share a long run of words (a reprint, a
  release), an online item whose file has no `krokai capture` record, and a captured one whose banked date its page's
  markup does not state - each a 🟡 line ending in what to read, with what krokai searched printed below. For a fact
  sliced from a non-English original, the listing shows the translation's recorded scope and method, and a
  translation stated partial is named. None of it is a verdict or moves an exit code.
- **EB-1A and O-1A published material is held per item, its passage and its outlet.** An item records its medium
  and what it prints about how it was made (a paid piece, a press release, the person's own, a wire copy ...), and its
  date is set beside the petition's received day. A new slot holds the passage that discusses the person - what it is
  on and the work it names; an item sliced from headline to date with no passage is named. An outlet's figure records
  what it counts (this edition, the whole site, every edition), who measured it, and whether it is another outlet's
  figure banked for comparison; `petition status` names a figure whose measure belongs to another medium than the
  item's (visits for a print piece), an outlet whose figures are all its own, one with only a statement of whom it is
  for, and an independent figure with no provider - each a 🟡 line, never the exit code. An old `--side item|context`
  fact is told what it lacks. The client's question asks for every piece and how it came about; the request list
  asks for the same figures for other outlets (intake kit revision 12).
- **EB-1A and O-1A prizes or awards are held per award.** The award's record now holds what it was given for, how it
  names its recipient (the person alone, with others, in a team's list - or only a team, an employer or a product) and
  what was received (won, placed, finalist, nominated, a fellowship, a grant ...). That year's call, rules and winners
  belong to the award (`awards/selection`, bound with `--for`), never to the grantor, whose slot now holds who the
  grantor is; coverage by others is `awards/recognition`, checked for independence (relation `grantor` is new). O-1A's
  awards hold the same slots in O-1A's words. `petition status awards` names a team award that does not list the
  person, an employer's or a product's award, a result that is not a win or a place, coverage only from the grantor,
  an award with no year's selection, an award dated after the day the petition's own draft was received (casefile.json
  «filed», kind `received` - nothing until one is recorded; never another draft's day) and an award sliced from a
  support statement registered in `krokai letters` - lines to read, never a verdict or an exit code. The questionnaire
  asks about team lists, nominations and finalist places; the request list asks for each grantor's own page about
  itself and, for each award, for that year's rules, its winners list and coverage by others (kit revision 9: an older
  list lacks those lines - `requests make --update`). Facts banked under `awards/grantor` before keep working.
- **A criterion's own research protocol.** `krokai agents --petition eb1a --criterion awards` (and O-1A's) now prints
  what the awards criterion's research reads beyond its own address, which passages to bank as entries of their own,
  the criterion's own mistakes before every criterion's (funding offered as a prize, an award naming only the employer
  or the product, a team list without the person, a nomination or a finalist place offered as receipt, the grantor's
  fame offered as the award's, today's rules page for an earlier year ...) and when to stop - from a `protocol` block
  in the category data: addresses read against the packs like every other address, krokai's own questions, never the
  law's words. A criterion with evidence slots now banks its facts BEFORE `petition choose` (step 3), and the AAO
  step says that an index row is never how the AAO decided and its count is no statistic.
- **Membership: the admission rules per level and edition, who judged it, the association's profile.** EB-1A and O-1A
  (8 C.F.R. § 204.5(h)(3)(ii); O-1A's (o)(3)(iii)(B)(2)): a membership is banked per level with its holder (the person,
  an employer or an institution), what its document records (admitted, elected, nominated, a licence ...) and its end
  day if it ended; its admission rules per membership (`--slot membership/rules --for F-n`) in the edition in force at
  admission - a title page and an article may be two facts, their needed values read together; who judged the
  admission (`membership/review`, an independent source named) and the association's own field, scope and size
  (`membership/association`, per name). A nomination, an invitation, an application, a licence or an employer's
  membership banked as the membership is named to read (🟡). The questionnaire asks one plain question naming
  fellowships, past and paid memberships; the request list names the five documents (kit revision 11). A rules fact
  banked per association name before reads «no For line» - no membership holds it silently. EB-2 NIW's membership
  takes the three new attributes as optional (a slot two categories share keeps one shape).
- **Membership: rules of another edition or level, and rules or judges resting on a letter, are named.** EB-1A and
  O-1A: `petition status membership` and `petition map` set each membership's admission rules beside it - a period the
  rules' facts hold that does not include the membership's admission day (or holds only part of it), rules none of
  whose facts holds a period, and a rules level other than the membership's (case and spaces aside; both printed) are
  each named to read (🟡); so are rules or a judges' record sliced from a support statement a person registered in the
  letters register (an AAO decision found a membership unshown on an officer's letter with no bylaws). Never the exit
  code; a rules fact banked per name before is set beside no membership. A membership's judges' record given by the
  association itself reads «the grantor's statement about its own membership» (it said «award»).
- **Membership has its own order of research.** EB-1A and O-1A: `krokai agents --petition eb1a|o1a --criterion
  membership` prints, after every slot's ready command (still inside the first 2 000 characters), the criterion's own
  reading list (letters of support, comparable evidence, the final merits; O-1A in 2 USCIS-PM M.4's terms), the
  passages to bank as entries of their own (the criterion's two clauses, the guide's sentences on levels of
  membership, each fellow example, its list of factors that do not suffice by themselves; EB-1A also its note on a
  past membership), the criterion's own mistakes as questions (another level's rules, or today's for an earlier
  admission; a title taken as the test; judges named with no record of their standing; the association's work judged
  instead of its candidates; rules resting on an officer's letter; a nomination or a license offered as membership; a
  group that is no association; an office offered as membership) and when to stop. Every criterion's step 8 now names
  `krokai check --pm-history` (USCIS's list of Policy Manual updates for the chapters a section cites).
- **The one-time award has its own evidence slots.** EB-1A and O-1A: a single award offered instead of three criteria
  (8 C.F.R. § 204.5(h)(3), second sentence; O-1A's (o)(3)(iii)(A)) is banked with `facts add --slot one-time/award`
  (name, grantor, date, what it was for, how the person is named, what they received) and how others report it with
  `--slot one-time/coverage --for F-n` (a source outside the grantor and the petitioner); `petition status one-time`,
  `petition map` and `agents --criterion one-time` read them, the latter with the route's own mistakes. It is never
  counted toward the three criteria. The questionnaire asks one question for it and the request list names its two new
  documents (kit revision 10): a questionnaire or request list made before reads that block as added later (🟡,
  `make --update` adds it), never as one it lacks.

### Fixed

- **`krokai upgrade` in a pip install brings the optional libraries to krokai's floors, and `doctor` names one below
  them.** `upgrade` ran `pip install -U krokai`, which names no extra, so pip kept every library as it was - measured,
  an install upgraded to 0.36.0 kept pypdf 6.21.4 under 0.36.0's own floor (7.4.2), and that pypdf reads some
  decisions' words differently (a correct quotation of Matter of Dhanasar read ALTERED). It now runs
  `pip install -U "krokai[<the extras whose libraries are installed>]>=<installed version>"`: pip lifts exactly what the
  new floors no longer admit, and the lower bound makes a library pip cannot install stop the update loudly instead of
  pip reaching for an older krokai. `krokai doctor` compares each installed engine with the floor this krokai declares
  and names one below it with the one command for this install (pip, pipx, uv tool, a clone); `upgrade` says the same
  after a clone's `git pull`, which never moves the libraries. An `upgrade` runs the code of the version already
  installed, so this works from the upgrade AFTER this release: this time, run `krokai doctor` and the command it
  prints (or `python -m pip install -U "krokai[all]"`).
- **The repair of split words no longer takes real word spaces out of scanned AAO decisions.** On an OCR text layer
  (the AAO's decisions: invisible text, each word its own run, stretched by the OCR engine to the box it found in the
  scan) the repair below read «of Dhanasar» as one word: the engine drew «of» wider than its letters, so its box ended
  just before «Dhanasar» and the space pypdf 6.x printed went - a correct quotation of the decision read ALTERED and
  `check --filing` said «to fix». Measured over 166 law PDFs under pypdf 6.21.4: 395 real word spaces in 133 decisions,
  every one after a run larger than the next. On a page krokai counts as OCR (the same rule `library` uses) a space is
  now taken out only where the first run is no larger than the next; a typeset page joins as before, and so does a word
  the OCR split into two runs of one size. pypdf 7.1.0 and later print no space there at all («Matter ofDhanasar», 1 771
  such places after a stretched run on the same shelf): neither the layer's boxes nor the blank on the scan tells that
  apart from a word the OCR split, so that reading stands and the OCR advisory beside the flag names it - compare the
  page image. Cached PDF text is read again once (the extractor version moved). (K449b)
- **A word pypdf splits inside a PDF is read whole: Matter of Dhanasar's own sentence no longer reads ALTERED.** pypdf
  decides a space from the PDF's operators, and that rule moves between its releases: pypdf 6.21.4 printed EOIR's
  Dhanasar as «we cons ider its potential prospective impact», so the decision's correct sentence read ALTERED and the
  broken form VERIFIED; 7.4.2 prints that page whole but splits words in AAO decisions («indi vidual's», «th ese types
  of evid ence»). The two-engine chooser could not see it (a few split words move no count). Now a space pypdf prints
  between two glyphs is taken out where PyMuPDF prints none and draws the two glyphs touching on one baseline, at one
  size, nearer than poppler's word break (0.1 of the size) - the corpus copy is repaired, the checker forgives nothing
  new. Measured over 366 law PDFs: under pypdf 7.4.2, 373 of 1 113 pypdf-only spaces go and PyMuPDF's 1 387 own spaces
  stay as they were; where PyMuPDF glues words pypdf spaced (two BIA decisions) the gaps stand at 0.1 or more and
  nothing is joined; a raised footnote digit keeps its space. Without PyMuPDF the text reads as before. Cached PDF text
  is read again once (the extractor version moved). (K448)
- **Step two's «evidence no section declares» names the category's own chapter.** `petition status final-merits`
  pointed every category at EB-1A's 6 USCIS-PM F.2(B)(2) - an EB-1B, O-1A or O-1B reader was sent to another
  classification's guide; the line now names the category's own step two (EB-1B F.3(B)(2), O-1A M.4(C)(4), EB-2 NIW
  F.5(B)(2) ...). (K440c)
- **A whole Policy Manual chapter cited reads «exists» when its copy is on disk.** A chapter with no lettered sections
  (6 USCIS-PM E.9) read «not checked - a Policy Manual path deeper than a section and its numbered part» beside its own
  downloaded copy; the copy bound to the chapter now answers for it. (K440c)
- **A quotation filed at two places no longer borrows its law address from the other place.** Measured: a letter
  quoting one sentence of 8 C.F.R. § 204.5(h)(3) under § 204.5(h)(3) and, later, under § 214.2(o)(3)(iv) read VERIFIED
  with its address MATCHED, and `check --filing` exited 0 - the citations of every place were folded together, so the
  right one lent its address to the wrong one (a guide citing the right section did the same for a letter). Now a
  place whose own citations, and the citations printed right beside its quotation (on its line, a few characters
  away, no other quotation between), both point at a document that lacks the words makes the row FOUND_ELSEWHERE:
  REPORT.md's «Difference», a console line «PLACES DISAGREE» and the work list name that place and the place whose
  citation holds the words; result.json carries `place_disagrees` and each site's `adjacent`. A neighbour's citation -
  the next line, the next table row, a bracket past another quotation, farther along the line, the next paragraph -
  adds no claim, nor a place citing nothing or only a source not on disk; a quotation at one place reads as before.
- **A petition section that holds only its krokai block no longer counts as written because of a byte-order mark or
  invisible characters.** Measured: a section saved as «UTF-8 with BOM» (Notepad's option, Windows PowerShell 5.1's
  `-Encoding UTF8`) holding nothing but its block read as written - `petition status` printed «criteria argued: 3 of
  10» over three empty sections and no «declared, not written» line, and with one section declaring three criteria the
  letter assembled to the mark's 3 bytes and `close --filing` read ALL CLEAR. A no-break space, a zero-width space or
  a word joiner alone did the same. A section now holds letter text when it holds a character that is not whitespace,
  a control or a format character; `petition status`, `petition map`, `decide` and `close` read it that way. The
  letter still opens with the first section's mark, and `assemble` no longer refuses a first section holding only its
  block and a mark as «does not end with a line break».

- **`facts add` refuses a date the calendar does not hold, and checks a value against every slot it is banked in.**
  Measured: `--set date=2024-13-12` (and `--side item --date 2024-13-12`) stopped with a traceback (exit 1);
  `2024-02-30` and `2024-11-31` were taken as «rests on your word», and the banked value then dropped its line about
  the received day; `2024-00-12` was read as December 12. Each is now refused naming the value (exit 2), and a banked
  date no reader can turn into days is named by `petition status` (a bank edited by hand to month 13 had stopped
  `petition status` and `petition map`). With two slots at once (`--slot commercial-success/record,
  commercial-success/part --set kind=film`) a value was checked against the first slot only - the reverse order
  refused it; now each slot's own definition checks it, a refusal names the slot, and the dry run prints the value
  under each slot that reads it differently.

- **`close` no longer reads a check that stopped matching the matter as current.** Measured on a matter whose round
  closed ALL CLEAR: after a clean check, deleting the fact bank or editing one figure in it, adding a filed document
  that holds only a fact reference, adding a .pdf to the filed folder or a guide with an invented quotation,
  deleting the only filed draft, and hand-setting the record's filing decision to {} each left `close` at «read every
  one as it stands ... ALL CLEAR» while a fresh check read 1, 3 or 4. Now the check's record binds the fact bank
  (both profiles: a change asks for a new check) and, under `--filing`, every file of tiers A and B that `check`
  reads or names; a filed document the check read that is gone, and a new one holding a fact reference, need a new
  check under both profiles; a record whose decision is not a code and its counts is read as damaged, never as
  «nothing to fix»; and under the default profile a red fact reference the check read is named (🟡) and withholds
  ALL CLEAR. The default profile still treats a renamed or copied draft as checked, and ignores a .pdf, a guide and
  a note with nothing to examine. What you do: when [9] says the check is not current, run `krokai check` again.
- **Law words cited to an exhibit are asked of that exhibit, and a fact marker that compared nothing is not
  examined.** Measured on fresh matters: a filed sentence quoting a rule's words «(Exhibit B-1)» passed `check
  --filing` (exit 0) the moment a law file held them - B-1, whose text lacks them, was never opened; a letter whose
  only reference was «a great commercial success [F-001]» (no date, amount or number to hold) counted as examined,
  exit 0 instead of «nothing filed» (4). Now a quotation the law corpus holds is asked of each exhibit its filed
  places cite as the words' source: held clean - it passes; not in the exhibit's text - a new reason to fix, «law
  words cited to an exhibit», whose advice is to cite the law right after the words or the exhibit that holds them
  (never to change a correct quotation of the law); a picture, an OCR layer, no file or no record line - not
  checked, as for any evidence quotation. REPORT.md names the law file beside the exhibit's answer; result.json's
  «exhibit_quotes» counts them under «law», and «filed» gains «facts_nothing». The default profile's codes are
  unchanged. What you do: read each such line - cite the law, or the exhibit that truly holds the words.
- **A research note no longer decides a filed exhibit quotation; each filed place answers for itself.** Measured on
  fresh matters: a letter citing Exhibit B-1 for words only A-1 holds went from `check --filing` exit 1 to 0 once a
  research/ note quoted the same words under A-1; a guide, a second filed letter or a later use in the same letter
  did the same; a note naming an exhibit passed a filed quotation that names none (4 -> 0), and a note citing a
  regulation turned a correctly attributed one red (0 -> 1). Now tier C neither vouches nor alarms (the exhibits
  asked, a miss's kind and its citations come from the tier A / B places), and every filed place that cites an
  exhibit is answered by that exhibit - the quotation passes only when each one holds it. REPORT.md names the place
  to correct. What you do: correct the citation at the named place; a note in research/ changes nothing filed.
- **Figures the slice does not print no longer pass the fact check.** A full logic audit reproduced thirteen
  sentences that read 🟢 SUPPORTED, filing code 0, against a slice that does not print their figure - «$312» held by
  «$312 million», «$2-3 million» by «$2-4 million» (a range's upper end was dropped), «-$52 million» by «$52 million»,
  «15%» by «15 units», «€3,5 million» by «€3 per ticket», «US$700» by «CAD $700», «USD 100» by «CHF 100», «1998
  million copies» by «In 1998» - and four more («Rs. 12 lakh» by «Rs. 12 crore», «$200-300» by «$200-$400»,
  «1.234.568 €» dropped). The sentence and the slice now go through one reader: a scale word is one value on both
  sides, both ends of a range are figures, a glued minus is a sign, a percent is held by a percent (or a «%» header),
  a decimal comma beside a currency, a scale word or a percent is read, «Mio.» / «Mrd.» / lakh / crore are scale
  words, a code beside «$» names that dollar, every ISO 4217 code is a currency (in capitals), a year before a scale
  word is a count, a figure after «page» takes no scale, and a notation krokai does not read is named «a notation
  krokai does not read» instead of being dropped. Each such line says why («the slice prints it as $312 million - a
  scale word makes one value», «without a minus», «as a plain number, not a percent»). «$2,000,000 to $3,000,000»,
  «2,» + a line break + «500», «On page 22 *Million Views*» and «3,5 млн руб.» now read SUPPORTED. The slice index
  masks each pass once - linear on a whole exhibit (the exhibit-figures advisory and `facts import` index whole
  exhibits).
- **A figure's scale and an amount's currency in the fact check.** A count written with a scale word was read as
  its digits: «42.3 million streams [F-003]» read 🔴 NOT_IN_SLICE against a slice printing «42,300,000» (and
  «2,100,000» against «2.1 million»), while «2.1 thousand» passed against «2.1 million». A count now takes its scale
  as an amount does (a word is one value, «a $5-million grant» too; «42.3M» holds either reading - a glued letter may
  be a unit); a year never takes one; a Russian original's «млн», «млрд», «тыс.» count. And an amount was held by its
  value alone: «$312 million [F-008]» read 🟢 SUPPORTED against «RUB 312,000,000». An amount now keeps its currency
  marker ($ / US$ / USD / dollars; C$, A$, HK$, NZ$, S$ each their own; € / EUR; £ / GBP; ₽ / RUB / rubles / руб.;
  ₹ / INR / Rs.); a slice holds it with the same marker or as a bare figure (a currency in a table's header), and a
  «$» the slice prints alone holds any dollar - its own country's. Otherwise the sentence reads NOT_IN_SLICE and the
  reason names the slice's words («the slice prints this figure as RUB 312,000,000 - another currency»); the
  exhibit-figures advisory names them too. Measured on a copy of the commercial-success sample (9 verdicts changed,
  each a scale or a currency case) and 42 other test matters (one figure no longer missing, nothing else changed).

- **`facts add --for` repeats.** A second `--for` silently kept only the last flag; each flag now adds its fact ids (a
  comma list still works). A companion bound by fact now runs the slot's `independent` check, as one bound by name did.
  An empty membership companion reads «names an association», not «names a association».

- **`card --forms` knows whose form it reads; the I-765 08/21/25 is mapped.** Every filled form was read as the
  client's: a spouse's I-765 put the spouse's name and date of birth beside the client's. A map of schema 2 says who its
  «self» is (subject beneficiary | filer; each box's role self | principal | current-spouse, from a fixed table). A
  filer's form belongs to the person whose folder holds it (`<dir>/spouse/`, `<dir>/child-1/`). With several persons, a
  filer's form outside such a folder is not read (exit 4, the folders named), and krokai never attributes a form by the
  name in its boxes. Recognition no longer guesses: a box carried twice in one file, a page of another edition (it was
  a yellow line), or two maps that both fit means not compared. A blank form is not counted as compared. Fields held
  only by forms that agree with each other are FORMS ONLY, never «in agreement». `--json` adds each file's sha256 and
  the maps read with. The I-765 map was generated from the blank form read on uscis.gov on 2026-12-23 (Part 2's name and
  date of birth). A client-only matter reads exactly as before, apart from the additive `--json` keys.

- **The intake kit asks about the spouse and each child for a concurrent I-485** (kit revision 8). The questionnaire
  asks the spouse and every child entry for the A-number, the USCIS online account number, the passport or travel
  document used at the last arrival (its number, issuing country and last day) and the current physical address - the
  items Form I-485 (edition 09/18/26) asks of each applicant. Every new question is optional and says it is for a Form
  I-485 the person files with the client's; krokai never decides who files. The A-number and address answers join that
  person's card (`krokai card`); the account and passport answers are not compared yet. For eb1a, eb1b and eb2-niw the
  request list adds the spouse's passport and birth certificate, each child's passport, and the family members' I-94
  records, U.S. visa pages and notices, each resting on the Form I-485 instructions (09/18/26). A questionnaire or a
  request list made before revision 8 is not red for what it lacks: `krokai questionnaire` and `krokai requests` name
  the new questions and lines in a 🟡 line, never in the exit code, and `make --update` adds them - a child's new
  questions under that child's own number, nothing under a children block answered «none».

- `krokai card` holds persons: the client, the spouse and each child entry of the questionnaire (`client`, `spouse`,
  `child-<n>`). A concurrent EB filing hands USCIS an I-485 for the spouse and each child, and their names and dates of
  birth stand on the principal's forms too; the questionnaire asked them, but no family answer reached the card - and
  one that did would have sat on the client's own row. The intake kit's family items now name their person, `facts add
  ... --card --card-person <key>` writes «Card person: <key>» (no line = the client), and a pair is made only inside
  one person. With several persons the card prints one TO READ FIRST list across them inside its first 2 000
  characters, then a section per person, `--person <key>` one of them, and `--json` is schema 2 («persons», «person» on
  every occurrence and field row); a matter with only the client prints and serialises as before. `close` / `next`
  step [15] counts « of N person(s)». krokai never states who files or who is a derivative.

- `krokai petition index [--apply]` drafts the exhibit index USCIS's I-140 page asks for («identify these
  regulatory criteria in an index»), from the sections' evidence blocks: a heading per criterion - the category's own
  label and address, which `check-exhibits` maps back for every criterion of every category (a heading «<criterion id>
  - <address>» maps several to none) - and a row «- Exhibit A-1 - (pending)» per declared exhibit. Written
  only where no filed document holds an exhibit list (a person's own index with free-title groups included), never
  over a file, no description ever; the leads stay on the console. `check-exhibits`, step [17] and SIGNER.md name the
  rows still «(pending)»: a fresh draft agrees with the blocks by construction and read «nothing differs».
- `check-exhibits` names the exhibit files an online filing's upload asks otherwise of, in a section «FOR AN ONLINE
  FILING»: a file over 12 000 000 bytes, and whether it is over 12 582 912 too (USCIS's tips page says «12MB» and not
  which megabyte), a file whose own first bytes are no PDF, JPG or JPEG (a TIFF: «for some forms»), an encrypted or
  password-protected PDF (an owner password counts) - each with its exhibit id, and a labelled copy beside its
  original; a file with no exhibit id is looked at when it is a PDF or an image. The page's three sentences, its
  address and dates are quoted. A reading list: no exit code moves, and nothing prints when no file is named.
  `labels add` names a labelled copy over 12 000 000 bytes; `close` / `next` carry step [18] «exhibit files for an
  online filing» (never the gate). krokai never splits, compresses or re-renders a file.
- `check-exhibits` sets a petition's exhibit index beside its sections' evidence blocks: where the list groups exhibits
  under a heading, a bold row or a «Criterion» column that names a criterion of the matter's category - by its full
  regulation address, its id, a label of the category's data or a prong - a new «CRITERION GROUPS» section names each
  exhibit a block declares under a criterion whose group leaves it out (certain), and lines to read (a block arguing
  two criteria, an exhibit listed under a criterion no block declares, a section's text against its own block). Rows
  that follow argument prose take no group. A list with no such group prints nothing new; no exit code moves.
- `close` / `next` step [17] «exhibit index»: gated under the filing profile only, on the certain class; for EB-1A and
  EB-1B with no criterion group, `close --filing` / `next` name it absent and quote USCIS's I-140 page («Please identify
  these regulatory criteria in an index ...», page of 02/18/2026) from the category's new «index» entry.
- `petition map --json`: each row carries «exhibits_declared» - the exhibit ids the evidence blocks of the sections
  arguing it declare (`petition choose`), in id order, a banked fact standing for the exhibit it was sliced from; null
  when no petition workspace of the category was read, as «argued_in»; a banked fact whose entry names no exhibit is
  listed apart («facts_no_exhibit», only when there is one). The exhibit index comparison reads the same join; the
  console map and the format's number do not change. And the signer's page (SIGNER.md, `check --filing`) names the
  exhibit index's state in one line of «What a person must still read», as `close --filing` step [17] computes it -
  absent (EB-1A / EB-1B, in USCIS's words), not compared, exhibits the index leaves out of a criterion its sections
  declare them under (five named), lines to read, or nothing differs; no line when step [17] prints none. How the files
  travel to an online upload (step [18]) is never on the page. No exit code, result.json key or REPORT.md line moves.
- `krokai card` printed «NOTHING COMPARED: each field holds one occurrence» - and step [15] «each holds one
  occurrence» - when a field held two occurrences set side by side (another script, a date krokai does not read); both
  now say how many fields stand side by side.

### Security

- **pypdf before 7.5.0: one more advisory, and no release that fixes it yet.** pypdf's maintainers published
  GHSA-rvrg-hgq3-7xhv on the project's own advisory page (medium, «Possible large memory usage for decoded streams»;
  published 2026-12-14, updated 2026-12-28): every release before 7.5.0 is affected. On 2026-12-28 PyPI's newest pypdf
  is 7.4.2 and GitHub's reviewed database does not hold the advisory yet, so the floor stays `pypdf>=7.4.2`; krokai
  raises it when 7.5.0 is published. krokai uses pypdf only to read PDFs: a crafted PDF could make it use too much
  memory.

### Upgrading from 0.36.0

Measured on Windows on throwaway installs of 0.36.0 from PyPI with `[all]` and the PDF engine an earlier upgrade left
behind (pypdf 6.21.4), each with a matter 0.36.0 made, with pipx 1.22.0 and uv 0.14.0:

- 🔴 Installed with pip: `python -m krokai upgrade` (0.36.0's code) takes 0.37.0 and leaves pypdf 6.21.4. Then
  `krokai doctor` names pypdf below this release's floor with one command; run as printed, it installed pypdf 7.4.2,
  and `doctor` named nothing afterwards. `python -m pip install -U "krokai[all]"` did the same. From 0.37.0 on,
  `python -m krokai upgrade` names the extras you installed: run once more, it lifted pypdf 6.21.4 to 7.4.2.
  `krokai upgrade` run through the install's `krokai.exe` still stops before pip, changes nothing and prints the
  `python -m krokai upgrade` command.
- Installed with pipx: `pipx upgrade krokai` took 0.37.0, and pypdf read 7.4.2 after it. 0.36.0's own
  `krokai upgrade` ends in pipx's traceback (`PermissionError`, WinError 32), and the install reads 0.37.0 afterwards
  all the same.
- Installed as a uv tool: `uv tool upgrade krokai`. 0.36.0's own `krokai upgrade` took 0.37.0 while printing «Failed
  to install entrypoint»; `uv tool upgrade krokai` then had nothing to do, and pypdf read 7.4.2. A uv install pinned
  to a version stays on it; `uv tool install krokai@latest` takes the new release.
- A matter 0.36.0 made: `krokai doctor` found its assistant block current in all three layouts and named no engine
  below a floor after each upgrade; `evidence`, `letters`, `check`, `check --filing` and `next` ran on it without an
  error.

## [0.36.0] - 2026-12-23

Take this update on every machine that reads PDFs with krokai: it requires the PDF engine pypdf 7.4.2 or newer.
pypdf's maintainers published 20 security advisories - a crafted PDF can make pypdf use too much memory - for the
releases 0.35.0 still allowed (pypdf 6.21.4 .. 7.4.1). What changes for you, in short:

- 🔴 A pip install: `krokai upgrade` updates krokai and leaves the installed pypdf as it is - pip does not remember
  the extras you installed. Run once: `python -m pip install -U "krokai[all]"`; then
  `python -c "import pypdf; print(pypdf.__version__)"` prints 7.4.2 or newer.
- pipx and uv tool installs: `pipx upgrade krokai` / `uv tool upgrade krokai` bring pypdf 7.4.2 along (measured on
  installs that held pypdf 6.21.4).
- `krokai decide` - a register of what a person tells krokai (which criteria the letter argues, which reading-list
  entries a person read), and SIGNER.md beside REPORT.md: one page for whoever signs.
- A salary benchmark held where its publisher prints each part: a workbook cell (`facts add --cell`), the
  publisher's own notation (a fiscal year «2023-24», an ISCO-08 / OKZ / NCO-2015 code, gross / net / CTC), a file
  unpacked from an archive (`evidence derive --kind unpacked`).
- `check-exhibits` reads a labelled copy, a translation or an unpacked file the evidence record derives from an
  original as that original's companion, not as a duplicate.

How to take it: «Upgrading from 0.35.0» at the end of this section - then `check` once in each matter.

### Added

- `agents --petition <category> --criterion <id>`: a criterion that compares salaries (EB-1A, O-1A and O-1B high
  salary, the NIW's salary) opens with its sources block - where a person saves each publisher's file and the
  mistakes measured so far: BLS OEWS (the HTML tables lack percentile wages; «(XLSX)» is a .zip - `evidence add`,
  `evidence derive --kind unpacked` and `facts add --cell` printed as ready commands), Rosstat's survey by
  occupation (odd-year Octobers, ОКЗ groups, RAR files, Russian), PLFS's July-June reports, India's assessment year
  and the Income Tax Act, 2025's tax year, «Rs.» printed outside India, gross / net / CTC. Each line ends with the
  pages it rests on and the day each was read; the block ends inside the first 2 000 characters an agent's tool
  shows. The text lives in `petitions/_sources-salary.json`, read from the shipped folder - never in salary.py or
  a comparison view. Help text: never a verdict, never the exit code.
- `evidence derive <file> --from <archive> --kind unpacked`: a file taken out of an archive the record holds - the
  .zip a publisher's «XLSX» link serves (BLS), the RAR of a wage survey (Rosstat). A zip member is checked by its bytes:
  a member of the file's size whose sha256 is the file's, named on the derive line; a workbook opened and saved again
  is refused («holds no member of these bytes»). krokai reads no RAR or 7z: such a file is recorded «not verified -
  krokai reads no RAR», never «the same». A file that is no archive and a workbook package (an .xlsx is a zip of XML
  parts) are refused. `evidence` lists the unpacked files and names those not verified; `facts add --cell` names the
  archive a workbook's cells came out of; a checked member reads as its archive reads in the filing decision, an
  unverified one as «unpacked». Before (main 69e91f5), `--kind other` recorded any file as made from any zip, no member
  read. A legacy .xls taken out of a zip is checked and named «krokai reads no cell of it».
- `facts add --cell <sheet>!<A1>`: a workbook exhibit (.xlsx, .xlsm) is sliced by CELL - the slice is the characters
  the cell stores («132270», never the «$132,270» it displays), never a row krokai joined. `--row-cell` names the other
  cells of the same row (the occupation's code, its title), `--title-cell` / `--header-cell` / `--note-cell` the roles
  of a salary side, each its own slice; `check` reads every banked cell again (a cell that stores another value reads
  SLICE_GONE, the cell named). Refused, with the reason: a formula (its stored value is what a program computed), an
  empty cell or an error value, a cell inside a merged range, a header of another column or a merged header two columns
  wide, a row cell of another row, a footnote mark («#») unless banked with `--bound at-least` and its footnote's cell.
  Before (main 7e8519f), `facts add` on a workbook answered «no text a fact can be sliced from» and advised OCR; it now
  names the cell route and the sheets. A legacy .xls reads «not read». The .xlsx reader moved from `facts_import` to a
  new module `workbook` - `facts import` reads its tables through it, unchanged.

- **A foreign wage benchmark in its own notation** (K382d; design K382b D6-D8, D15). `facts add`'s `--period` takes
  the publisher's label: a fiscal year «2023-24», a month «October 2023», months «July 2023 - June 2024»; held by its
  own words, never by an assessment year («AY 2024-25» names the year after the income); compared by months where both
  sides are calendar-exact, a fiscal year «same» only as the same label. `--occ-code ISCO-08|OKZ|NCO-2015:<code>`: a
  code compared only within its system, never converted, a group never taken for its member (ОКЗ's control digit
  «2512.1» is no part of the code); an NCO-2015 row slice across two codes refused, a four-digit one named. `--basis
  gross|net|ctc` held to the row, header or note, a «basis» row only when declared. «Rs.» / «LPA» / «p.a.» read.
- **The figure hold reads other groupings of the same digits** (K382d, measured through `check`): «Rs. 13,00,000
  [F-001]» passed against a slice printing «12,00,000» (no token); «1,200,000» read red there, «98,765» against
  «98 765». Indian and space-grouped figures are one value, never computed («12 lakh» stays 12); a bare «12 345»
  stays two numbers. «Rs.» no longer ends a sentence, so «Rs. X [F-1] ... Rs. Y [F-2]» is one comparison.
  Changed on purpose: k382c `exact_pair` reads «basis» as a conditional row, as «bound».

- A salary benchmark can be held where the publisher prints each part of it. `facts add --side own|benchmark` takes
  `--title-from/--title-to`, `--header-from/--header-to` and `--note-from/--note-to` (each with `--*-to-nth`): slices
  of the same file as the row. The statistic and unit are held on the column header, the period and place on the
  title, the pay parts on the note, and every attribute on the row too - never on another part's slice. `check` holds
  a figure to every slice of the fact: a top-coded figure printed only in the footnote is supported. A benchmark row
  slice holding two occupation codes spans table rows and is refused; so is a header slice across columns. An entry
  without role slices reads as before. `--bound at-least` marks a figure the publisher prints as «equal to or greater
  than». It prints «≥» before the side on the console, in REPORT.md and as a «bound» row, and adds a `bound` key to
  result.json. A sentence part that cites the bounded side without «at least» or «or more» is named. Changed on
  purpose: «wage» no longer holds base pay, and a pay part named only inside an exclusion clause («Excluded are ...»)
  is not held. A percentile needs its phrase («90th percentile», «P90»), never stray digits. Overlapping years read
  «overlap», not «same» - the K271c pin says so now.
- `check` names a quotation the last check counted red that is no longer a quotation while its words still stand:
  dropping the quotation marks around a flagged quotation turned `check --filing` from exit 1 to 0 and nothing said
  so. Now the decision block names it (inside the first 2 000 characters of the output), REPORT.md has a «Decision
  register» section right after «Decision», result.json `decision_register` «seen» lists it, and `close` [9] names
  the count and no longer prints ALL CLEAR. Every later check names it again until the words are quoted again,
  corrected or taken out; a run on part of the matter, or one that stops, carries it. A list to read - no exit code
  moves, krokai does not judge the sentence, and no record or flag clears it.
- The matter's category, everywhere it is written: the attorney's answer to the questionnaire's «matter-category»
  (with its «by:» and who spoke), the petition workspace, the questionnaire's and the request list's headers. When
  two disagree, or the answer reads «not decided» beside a workspace, one line names each and what krokai builds with -
  `petition status` (first), `petition init`, `petition map` (and `--json` «category_homes»), `requests`, `close` /
  `next` [11] (or [13] with no workspace), REPORT.md «Decision register» and result.json. krokai chooses and changes
  none of them; no command is refused, no exit code moves.
- `check` names a setting that decides what it compares (the quotation floor, the Cyrillic switch, the tier, law,
  exhibit and skipped folders, the citation packs, the decision profile) when it differs from the last check and from
  krokai's default - «min_quote_length 200 (the last check: 45; krokai's default: 45)» - in its decision block,
  REPORT.md, result.json `decision_register` «seen» «settings» (every value, kept for the next check) and `close` [9].
  `close` [9]'s «the settings changed» now says which one moved. A list to read; no exit code moves.
- `krokai decide`: the decision register `.krokai/decisions.jsonl` - what a person tells krokai, kept and never
  verified. `krokai decide criteria awards judging [--not membership] --by "J. Doe" --typed-by team [--on <day>]
  [--why ...] --apply` records which criteria the petition letter argues (per criterion the last line holds); `--by`
  takes a name or initials, never a role word; `--withdraw <line> --why ...` takes a line back; `--history` numbers
  every line (holds / superseded / withdrawn), the only place a reason is printed. `petition status` sets each
  criterion's decision beside what the sections argue and names the criteria argued with no decision recorded, those
  recorded not to argue that a section argues, and those recorded with no section yet; `petition choose`, `close` /
  `next` [11], `check --filing`'s decision block, REPORT.md «Decision register» and result.json `decision_register`
  «told» carry the same. No exit code of `check`, `close`, `next` or `petition status` reads the register; `krokai
  decide` exits 1 while a line cannot be read.
- The reading list converges: each READING-LIST.md part-2 entry carries an id in its heading (`· r-9f2c1a0b`) - the
  first digits of a key over the entry's words (the quotation, the draft sentences, the source passage as shown, the
  source), folded as `check` folds text, so it survives a renumbering and typography; result.json rows carry `key`
  and `reading_part`. `krokai decide read r-9f2c1a0b --by "J. Doe" --typed-by attorney --apply` records that a person
  read entries of the LAST check's part 2 (part 1 and an id the last check does not hold are refused, exit 3); the
  next check leaves those entries out of part 2 while their words stand and says how many and by whom - an edited
  sentence, quotation or passage lists one again, and so does a `--judge` doubt. `close` / `next` [9] count the
  part-2 entries with no read recorded in a plain line; `--withdraw` takes a read back; `--history` says whether each
  read stands or lapsed. A read never reaches an exit code.
- The signer's page: under the filing profile `check` writes SIGNER.md beside REPORT.md (at most 60 lines, its path in
  the first block of the output) - what was compared, this run's decision, what a person must still read (part 1,
  part-2 entries with no read recorded, picture pages, files not read, passes resting only on a file an agent saved),
  what krokai saw since the last check, what a person told it (criteria lines and reads by who, typed by whom and day,
  lines counted by day), the decision register's sha256 and line count, and one fixed sentence on what krokai never
  checks. It carries no reason a person gave and no verdict about a record. `close` / `next` [9] name, in a plain line,
  the register lines added after the last check read it (counted by bytes, not by the clock), and the reading-list
  line counts its reads «after the last check» the same way. Nothing on it moves an exit code; a compat check writes
  none.
- The client questionnaire asks about the people who may write letters (intake kit revision 7, the «letter-writer»
  block): the name as their own papers write it, position, organization, how the client knows them, how they know
  the work, and whether they worked, published or were funded together - facts, never a judgement of the writer.
  `krokai letters` sets the answers beside the letters as client leads - beside the registered signer whose sliced
  name matches, else beside the letter whose file holds the name («no letter registered yet» for a candidate),
  else in a list of their own - the client's words, never written into the register, never the exit code.
- `krokai requests`: under a line whose files belong to support letters, «of these N files, n are registered
  support statements (krokai letters)» and how many belong to letters nobody registered.
- `krokai questionnaire`: an optional block krokai's kit added after the file was made («since» in the kit) is a
  🟡 line naming `make --update`, never a block the file lacks - before, every older questionnaire would have read
  exit 1 and turned `close --filing`'s questionnaire step red after an update. A deleted block stays red.
- Name leads no longer read «/s/» or a possessive «'s» as the initial S.

- `petition status <criterion>` and `petition map` set beside each fact sliced from a support letter what the
  letters register holds about it: «register: signer recorded · CV B-5 · 1 tie» (and, when they apply, «🟡 changed
  since stated», a gone file, a tie on a fact the bank no longer holds, «via the signer» on a file an agent saved,
  text a person was to fill), «register: excluded as not a support statement - <who> (line N)», or «no register
  line» for a letter nobody registered (captioned as a letter in a draft's exhibit list, or a fact of doc-kind
  letter). The map carries it inside the cell's parentheses and as «register» in `--json`; a foot names `krokai
  letters <id>`. A line to read - never a verdict, a count toward the threshold or an exit code; a fact from an
  exhibit that is no letter, and a matter with no letter and no register, print as before. Why: the AAO decision
  behind the register (FEB042026_01B2203) gave a letter no weight once its named writer disowned it - the moment
  to see that nobody recorded a letter's signer is when the criterion is chosen, not only at filing.

### Changed

- `check-exhibits` reads the files the evidence record derives from an original - a labelled copy (`labels add`
  records one), a translation and its translator's certificate, an excerpt, an OCR copy, a file unpacked from an
  archive, any `evidence derive --kind` - as companions of that exhibit: no longer «DUPLICATE», and a certificate is no
  longer a file «without an id». A synthetic EB-1A matter (seven exhibits, a labelled copy of each, one translation)
  read 7 of 7 ids «DUPLICATE» and the certificate «without an id»; it now reads DUPLICATE 0, and one block in the
  DUPLICATE section names each exhibit's companions with the record's kind and paths. Still DUPLICATE: two originals
  of one id, two derived files of one original and one kind (two labelled copies), a recorded translation beside a
  file only its name calls a translation; an archive's members are different files. A certificate whose name reads
  another id stays there and is named. A matter with no derive line reads exactly as before (two real packages
  measured byte for byte); no exit code moved; `check` reads exhibit ids as before.
- `petition status`, `petition map` and `close` [11] no longer call a section that holds only its krokai block
  «argued»: its row reads «declared in 02-judging.md - no text yet», and «criteria argued: N of M» counts the
  sections holding letter text, with the criteria declared in a section with none named beside it («· 2 more
  declared in a section with no text yet (membership, judging)»); `petition map --json` lists those sections as
  «no_text_yet». Three declared, empty EB-1A sections had read «criteria argued: 3 of 10 - at least 3». No exit
  code moves: such a section already carries its own red «declared, not written» line.
- `petition confirm --from` refuses a link that closes a cycle (01 from 02, 02 from 03, 03 from 01 had each
  confirmed with exit 0, and the letter assembled); `petition status` names, 🟡, a cycle written by hand or by
  an older krokai.
- `petition confirm` binds the summary it confirms, not only the section's text: «summary_of» holds the text's
  hash «+» the summary's, and `petition status` names a section whose own summary changed since («its summary
  changed since it was confirmed»). A summary edited after its confirmation, its text untouched, had still read
  confirmed. A section further down a chain of «written from» is named on the line of the section it rests on
  («resting on it in turn: 03-membership.md»). A confirmation an older krokai wrote (the text's hash alone) is
  listed once as one that never bound the summary; an older krokai reads a new one as «its text changed» (yellow).
- `petition status` and `close` [11] compare the letter with the sections joined in the manifest's «order»: a
  letter changed by hand since its last assembly, sections standing in another order than «order», and a section
  the letter still holds that «order» no longer names are each named, red, and gate [11] in both profiles, as a
  section not in the letter does. Two sections swapped, a paragraph typed at the letter's end and the last «order»
  entry dropped had each read «letter: it holds every section as it stands now» and [11] ✅. `petition status`
  exits 1 on them; `check`'s exit does not move.
- `krokai decide` lists a criterion declared in a section holding only its block as `petition status` does
  («declared in 02-judging.md - no text yet»), no longer «argued in».

### Security

- **The PDF extras require pypdf 7.4.2 or newer** (K433; `pdf` and `all` were `pypdf>=6.21.4`). pypdf's maintainers
  published 20 advisories for releases before 7.4.2 on the project's own advisory page - 19 medium, 1 low, the newest
  GHSA-rv89-cpj4-746j («< 7.4.2», 2026-12-17). GitHub's reviewed database held one of them (GHSA-vxwm-8m4v-3m2w,
  high there, «< 7.2.0», 26 days after the project published it), so Dependabot and a check of that database showed
  one advisory where the old floor admitted twenty. Nineteen let a crafted PDF make pypdf use too much memory; one
  concerns encrypted PDFs pypdf writes from a template (krokai uses pypdf only to read). pip keeps an installed copy
  that satisfies a floor, so the floor is how `pip install -U "krokai[all]"` brings the fixed engine; `krokai
  upgrade` in a pip install runs `pip install -U krokai` with no extras, which leaves pypdf where it is - see
  «Upgrading from 0.35.0».

### Upgrading from 0.35.0

Measured on Windows on throwaway installs of 0.35.0 from PyPI with `[all]` and the PDF engine an earlier install
left behind (pypdf 6.21.4), each with a matter 0.35.0 made, with pipx 1.22.0 and uv 0.14.0:

- 🔴 Installed with pip: `python -m krokai upgrade` (or `pip install -U krokai`) takes 0.36.0 and leaves pypdf 6.21.4 -
  pip does not remember the extras. Then run `python -m pip install -U "krokai[all]"` once: it installed pypdf 7.4.2.
  `krokai upgrade` run through the install's `krokai.exe` still stops before pip, changes nothing and prints the
  `python -m krokai upgrade` command.
- Installed with pipx: `pipx upgrade krokai` took 0.36.0 and pypdf 7.4.2. 0.35.0's own `krokai upgrade` ends in
  pipx's traceback (`PermissionError`, WinError 32), and the install reads 0.36.0 afterwards all the same.
- Installed as a uv tool: `uv tool upgrade krokai`. 0.35.0's own `krokai upgrade` took 0.36.0 and pypdf 7.4.2 while
  printing «Failed to install entrypoint»; `uv tool upgrade krokai` then had nothing to do. A uv install pinned to a
  version stays on it; `uv tool install krokai@latest` takes the new release.
- A matter 0.35.0 made: `krokai doctor` found its assistant block current in all three layouts; `evidence`,
  `letters`, `check`, `check --filing` and `next` answered as under 0.35.0.

## [0.35.0] - 2026-12-22

Take this update if a team prepares petitions with krokai: 0.34.0 set the client's documents and data side by side;
0.35.0 adds a register of the support letters and reads the record of each translation and its translator's
certificate. What changes for you, in short:

- 🔴 Under the filing profile `close --filing` stops at step [9], and `next` lists it 🔴, when a filed quotation
  passes in a translation whose certificate is not recorded, changed or gone - record it: `krokai evidence derive
  <translation> --from <original> --kind translation --certificate <file> --re-record --apply`. `check --filing`
  exits as before; its decision line names the passes in translations: no certificate file, the certificate's words
  not found, stated machine-made.
- 🔴 `krokai evidence add <file> --language ru` states a document's language; for a file recorded already it writes
  a kind of line 0.34.0 cannot read - update every copy on the team before anyone states a language.
- `krokai letters` - a register of the support letters: who signed each one (sliced from the letter), the relation
  it states, ties to the client on banked facts (`letters tie`), how it came with the request and the reply
  (`--via`, `letters link`), what changed since. `check --filing`, `close` (step [16]) and `next` list what it leaves
  open - never an exit code.
- Translations: a person states a translation's scope and method (`evidence derive --scope --method`), a translation
  taken in as an original is named with the command that records it, and a fact sliced from a translation names its
  original and certificate.
- `check` names a petition sentence part cited only to the client's own words (`exhibits/client-statements/`).

How to take it: «Upgrading from 0.34.0» at the end of this section - then `check` once in each matter.

### Added

- **What the support-letters register leaves open, on the surfaces read before filing (K380e2 - part 3b of K380).**
  The register recorded who signed each letter, the relation it states, ties, how it came and what changed since - and
  only `krokai letters` showed it. Under the filing profile `check` now prints its open items in the decision block
  (the first screen and the last) and REPORT.md «Decision»: letters nobody registered, no signer recorded, a
  placeholder, «via the signer» on a file an agent saved, a statement, tie or link made before its file or fact
  changed, a gone file, a damaged line - each with its ids and the command. `close` gains step [16], which lists the
  same, and `next` reads it as open, not blocking; result.json «letters_register» adds «unsigned», «agent», «changed»,
  «gone» and «broken». Never an exit code. A matter with no letter and no register prints what it printed before.
  Measured: on a probe matter the register's own advisory line stood at character 5 590 of `check --filing`'s
  output; with a nonzero exit an agent sees about the first 5 000.

- **How a support letter came, and the request and the reply beside it: `--via`, `--drafted-by`, `krokai letters link` (K380e -
  part 3 of K380).** The AAO gave no weight to a letter its named writer disowned when USCIS contacted him, and
  found nothing on file about what had been asked of him (FEB042026_01B2203). `krokai letters add <id> --via
  signer|client|team|e-signature|unknown --drafted-by signer|team|client|unknown` records how the letter came and who
  drafted it, as a person knows it; each entry prints them beside the evidence record's origin, day received and
  source of the letter's file - never merged - and names «came via the signer» (or «drafted by the signer») stated on
  a file an agent saved («read both»). `krokai letters link <id> --role request|reply|e-signature-certificate --file
  <path>` links a file the evidence record holds (a file it lacks is refused); each entry lists «request to the
  signer: on file ... | not recorded · the signer's reply: ...», never reading what they say, and counts the letter's
  contact lines without printing one. A linked file that changed is named, one that is gone is exit 1 of `krokai
  letters`; `--history` folds both. The exit codes of `check`, `check --filing` and `close --filing` do not move.
- **One letter alone, its history, and what changed since it was stated: `krokai letters <id>` (K380d2 - part 2 of
  K380).** The register is append-only and each statement keeps the file it was sliced from (path + sha256) or, for a
  tie, the fact's words at the time - but nothing compared them with the disk, so a letter replaced by a corrected scan
  or a re-banked fact kept reading as current. `krokai letters` now names each CURRENT statement whose file changed
  since: «the file changed since this statement (line N) - re-check the slice», with whether its words still stand in
  the file now, and each tie whose fact's words or exhibit changed: «F-002 changed since this tie (line N) - re-check
  the tie», with the command that restates it; a superseded statement is never compared, and a changed file is still
  held - never the exit code. `krokai letters <id>` (or `show <id>`) prints one entry - its signers, ties, leads and
  changed files, no candidate list; `--history` prints every line of the register, or of one entry, numbered, with who
  stated it, when, and whether it holds or which line superseded it - a line krokai cannot read is named with its
  reason. `check`, `check --filing` and `close --filing` print and exit as before.

- **Ties and name leads in the support-letters register: `krokai letters tie` (K380d - part 2 of K380).** The register
  recorded what a letter says about its writer, and nothing beside it showed what the matter's own files say about the
  same person: a letter calling its signer «an independent expert» while a banked fact shows the signer co-authored an
  article with the client (USCIS Policy Manual Vol. 6, Pt. F, Ch. 2 names the relationship as a factor). `krokai letters
  tie <id> --fact F-002 --kind co-author|supervisor|employer|...` records how a signer is tied to the client, stated by a
  person on a banked fact - the fact carries the slice (dry-run unless --apply; `other` needs --words; typed words
  carrying «independent» or a slot stop word are refused; --withdraw --why takes one back). `krokai letters` now sets
  each signer's ties beside name LEADS krokai found and never calls a tie: the signer's name in a banked fact's slice
  (an author list's initials too), another registered letter's signer, the casefile «beneficiary» in the CV recorded
  for that signer (when it is empty the line says the CV was not searched for it), and whether that CV prints the
  signer's name. Each lead says what was searched and ends «a name match - read both»; «no tie stated» is no verdict.
  A tie whose fact left the bank -> exit 1. `check`, `check --filing` and `close --filing` print and exit as before.

- **The support-letters register: `krokai letters` (K380c, K380c2 - part 1 of K380).** A matter's support letters
  carried nothing beyond their text - no signer, no relation the letter states, no CV, no signed date. Now a person
  registers each letter (`krokai letters add <id> --kind letter|expert-opinion|declaration|affidavit|employer-letter|
  other --by <who>`) and each statement is SLICED from the letter's own file, the way `facts add` slices: the signer's
  printed name and position (or «no signature block found»), the letter's own words on its writer's relation, the date
  it prints (or «no date found», or a typed day resting on that person's word), the CV (an exhibit the evidence record
  holds, «none-expected», «in-letter»). `.krokai/letters.jsonl` is append-only: the last statement per field holds; a
  line krokai cannot read is named and the command exits 1. `krokai letters` lists each entry, the candidates (a
  caption or a doc-kind fact) nobody registered, the exclusions (`exclude <id> --why`) a caption still names, a «[Name,
  title]» left in a registered letter; no word of krokai's says what a relation means. In `check`: the shared-wording
  comparison adds the registered exhibits and drops the excluded ones (a registered declaration is compared), and ONE
  advisory line - REPORT.md «## Letters register», result.json «letters_register» - names the candidates nobody
  registered, exclusions a caption still names, damaged register lines, placeholders; never the exit code, silent with
  no letter and no register.
- **A fact taken from a translation names its original and its certificate (K378g).** A fact `facts add` sliced from
  a translation read on `check`'s REPORT.md, `petition status` and `card` exactly like a fact from the client's own
  document. Now every fact surface carries one wording from `translations`: «a translation of <original>; certificate:
  <file>, bytes ok» (or «none recorded», «CHANGED since recorded», «GONE»), and what a person stated against the rule -
  «scope stated PARTIAL», «stated machine-made, no person revised it». result.json's fact rows gain «translation» (the
  original, the certificate, its state, the statements, the words); a slot fact whose translation has no intact
  certificate, or a stated concern, is a named line to read on `petition status` and counts on `petition map` - never
  a verdict or the exit code. `facts add` refuses a translator's certificate as a source (exit 2, naming the
  translation to slice), and krokai's own text copy (`.krokai/twins`, or a file carrying krokai's mark): a certificate
  recorded inside its translation's PDF refuses only a slice on its pages.
- **A person states a translation's scope and method (K378f).** A translation's record said what it was made from and
  which certificate names it, never whether it is complete nor whether a machine made it - 8 C.F.R. § 103.2(b)(3) asks
  for «a full English language translation», and the Policy Manual calls a translator's summary unacceptable.
  `krokai evidence derive ... --scope full|partial [--omitted <words>] --method machine|machine-revised|human` records
  them on the derive line - new optional fields on the known event (krokai 0.34.0 reads such a record as it is,
  measured); who translated is never recorded. Unstated, each reads «scope not stated» / «method not stated» on
  `evidence`, REPORT.md and result.json `translations` (`scope`, `omitted`, `method`; counts) - never «full» or «by a
  person». The filing decision names a translation stated PARTIAL and one stated machine-made with no person's
  revision («of them: ...»), never «not stated»; the exit code does not move. Beside a partial one krokai prints the
  Policy Manual's own sentence and its footnote 74 (read 2026-12-22). `--re-record` of the same bytes keeps the scope,
  the method and the certificate its line named (the certificate's sha256 as recorded - a changed file still reads
  changed) unless given anew; of other bytes it keeps none and says so; `--certificate none` records it without one.
- **A translation taken in as an original is named, and one command records it as one (K378e).** A translation added
  with `krokai evidence add` (under translations/, or named «…-EN» beside an exhibit id another original carries) was,
  to the record, the client's ORIGINAL: its passes counted as the client's own document, no certificate was asked of
  it, and nothing said so. `evidence`, `evidence text` and `requests` now name each one in the same words with the
  command that records it as derived - its original filled when the exhibit id names exactly one; krokai never links
  a file itself. The filing decision keeps counting such a pass as an original and says why beside the count
  (result.json: the decision's `unlinked`); `close` / `next` [12] 🟡. `evidence derive --re-record` takes a recorded
  file's line back with a `delete` line and writes the derive line - a translation taken in as an original, a
  translation recorded again with its certificate, a certificate taken in as a file of its own; the file stays where
  it is (before: move it out, `delete`, put it back, `derive`). Both lines are kinds every krokai reads - 0.34.0 reads
  such a record as it is (measured). An original whose bytes changed is never re-recorded; a certificate recorded as
  an original is refused on a derive line without `--re-record`.
- **A person states a document's language at intake (K378d).** krokai told a document's need for a translation from
  its letters alone: a Cyrillic text was named, a Spanish or French one, or a scan, never. `krokai evidence add <file
  or folder> --language es` records a person's statement (ISO 639-1 codes; `ru,en` for two languages; `zxx` for a
  file with no words; `eng` / `english` / `ua` refused with what to write) - on the intake line, or as a `language`
  line for a file recorded already. Any code but `en` puts the original on `evidence text`'s NEEDS A TRANSLATION and
  `requests`' «to finish» until a translation is recorded; `en` on mostly non-Latin letters is named and closes
  nothing. `evidence` counts the unstated originals per folder and groups the statements by the command that wrote
  them; `evidence text` lists them (and its JSON); `close` / `next` step [12] names the count 🟡, never a gate.
  `derive --language` comes from the original's statement when one language is stated; another is named; `en`
  refused. 🔴 The `language` line is a NEW kind of evidence-record line: a krokai older than this one reads such a
  record as written by a newer krokai («update krokai») - update every copy on the team before anyone states a
  language.
- **A petition sentence part cited only to the client's own words is named (K379c).** A `[F-nnn]` part whose every
  cited slice stands in `exhibits/client-statements/` read 🟢 exactly like one held by a certificate others issued.
  `check` now counts such parts of tiers A+B under the FACTS line («CLIENT'S OWN WORDS»), lists them in REPORT.md
  «Cited only to the client's own words», and puts `layers` and `client_words_only` on every result.json `facts` row.
  Whose words a slice is comes from the folder of the file its bank entry names (a recorded translation takes its
  original's), never from `--origin`; a part another marker's document holds is not named, and a file in no layer
  folder is neither named nor cleared («NO LAYER FOLDER» counts them). A reading list - never a verdict or an exit code.
- **Translations and the translator's certificate (K378c).** `check --filing` passed quotations held by a translation
  with no certificate, a half certificate or a machine translation, and named none. Its decision line now says, after
  «N in translations», how many have no certificate file recorded, whose certificate's words krokai did not find - 8
  C.F.R. § 103.2(b)(3)'s «complete and accurate» / «competent to translate ...» - and which carry a machine-translation
  marker; the exit code does not move. `close --filing` and `next` gate [9] only on a RECORD fact: a filed quotation
  passing in a translation whose certificate is not recorded, changed or gone. result.json gains `translations`
  (krokai-translations/1), REPORT.md «## Translations». `evidence derive --certificate-pages` records a certificate
  inside the translation's PDF (required then). Fixed: `requests` asked to take in a certificate the record held, and
  called a translation «ok» when its certificate had changed or gone. The words are a reading list - krokai never
  says a translation is right or certified. New agent rule 8.

### Upgrading from 0.34.0

Measured on Windows on throwaway installs of 0.34.0 from PyPI, each with a matter 0.34.0 made (the pip one with a
Cyrillic original, its translation recorded with no certificate, a support letter the draft's exhibit list names, a
filed draft quoting the translation, and a check), with pipx 1.22.0 and uv 0.14.0:

- Installed with pip: run `python -m krokai upgrade` (or `pip install -U krokai`) from inside the matter - run there,
  it also refreshes the matter's assistant block. `krokai upgrade` run through the install's `krokai.exe` stops before
  pip, changes nothing and prints that command.
- Installed with pipx: `pipx upgrade krokai`, then `krokai init . --claude-md-only` in each matter (the block pipx
  leaves differs from 0.35.0's). 0.34.0's own `krokai upgrade` ends in pipx's traceback (`PermissionError`, WinError
  32), and the install reads 0.35.0 afterwards all the same.
- Installed as a uv tool: `uv tool upgrade krokai`. 0.34.0's own `krokai upgrade` takes 0.35.0 too and prints «Failed
  to install entrypoint». A uv install pinned to a version stays on it; `uv tool install krokai@latest` takes the new
  release. Where `krokai doctor` says a matter's block differs, run `krokai init . --claude-md-only` there.
- 🔴 A translation 0.34.0 recorded with no certificate: the quotation it holds still passes `check --filing` (exit 0),
  and `close --filing` now stops at [9] («pass in a translation the record holds no intact certificate for»). `krokai
  evidence derive <translation> --from <original> --kind translation --language ru --certificate <file> --re-record
  --apply` records the certificate on the same file; after the next `check`, [9] reads OK.
- 🔴 Update every copy on the team before anyone states a language for a file recorded already (`evidence add <file>
  --language ...`): 0.34.0 reads that line as DAMAGED - its `evidence` exits 1 («update krokai before relying on this
  record; never edit the line»), its `evidence add` refuses (exit 1) and its `check` prints «1 damaged manifest
  line(s)». A language given on a file's intake line is read by 0.34.0 as before.
- A support letter the draft's exhibit list names: `krokai letters` lists it as nobody registered, `check --filing`
  prints the register's open items in its decision block and `close` step [16] lists them - never an exit code.
- An installed 0.34.0 states this release by itself once it has been 24 hours on PyPI (one check a day at most; off
  with `KROKAI_UPDATE_CHECK=0`).

## [0.34.0] - 2026-12-17

Take this update if a team prepares petitions with krokai: 0.33.0 opened a matter with the questionnaire and the
request list; 0.34.0 sets the client's data side by side, gives each criterion its evidence slots, and lets the
filing decision rest only on files the evidence record holds unchanged. What changes for you, in short:

- 🔴 Under the filing profile an exhibit's words pass only from a file `evidence add` took in with these bytes, and a
  law file with no krokai download or `intake` statement is NOT CHECKED (exit 4). 0.33.0 passed an invented
  sentence in a file nobody had taken in - run `check` once in each matter after upgrading.
- `krokai next` says what to do now in a matter, step by step; `--help`, `init` and the matter's assistant block
  name it first.
- `krokai card` sets the client's data (names, birth, passport, jobs) from the questionnaire and the documents side
  by side and names each difference; `card --forms <dir>` adds a filled I-140 (edition 06/07/24) - a form krokai
  has no map for is «not compared», never guessed.
- Evidence slots for eight of EB-1A's ten criteria, every O-1A criterion but high salary and EB-2 NIW's exceptional
  ability, `krokai petition map` with every criterion and prong in one view, and the questionnaire and the request
  list asking for them (intake kit revision 6).
- `evidence add <file> --exhibit A-1` records the exhibit id, so a camera's IMG_0001.pdf answers for A-1; `krokai
  evidence text` lists picture pages, OCR that reads as Latin look-alikes, and documents still to translate.
- The request list: what stands in a missing document's place, a file sent back with its reason, the team's own
  dates and counts beside a line, and the missing lines in the client's language.
- `check` prints its decision first and last; result.json is a versioned contract (`krokai agents --result-json`);
  `krokai intake --existing` states how a law file krokai never downloaded got its text.

How to take it: «Upgrading from 0.33.0» at the end of this section - then `check` once in each matter.

### Added
- **The client data card reads filled forms: `krokai card --forms <dir>`** (K391d). A form's box joins a card field
  only through krokai's map of that form AND edition (`petitions/forms/`; the first: the I-140 06/07/24 - Part 3's
  family, given and middle name and date of birth): page 1 must print the map's edition line and the PDF's boxes must
  be the map's, exactly - an old edition is never read through a new map. A form date is read in the format the form
  prints beside its box (mm/dd/yyyy), never the other way round; the boxes of other persons (the filer of Part 1, the
  spouse and children of Part 7, the signatory, interpreter, preparer) are counted and never read as the client's;
  checkboxes are not read. A form with no map, or with other boxes, is «not compared» (exit 4); a mapped box the two
  PDF engines read differently is not read (exit 3); a map that does not load is exit 1. The PDF is read in memory,
  never through the `.forms.txt` report. `dump-forms` now stamps its files with its own name (they said
  `krokai form-dump`, a command that never existed). USCIS's own PDFs are AES-encrypted: pypdf reads them only with
  the `cryptography` package installed - without it the card says «read by PyMuPDF only» and the two engines are not
  compared (measured on the blank I-140 at the release; with `pip install cryptography` both read it).
- **The client data card: `krokai card`** (K391c). Each field of the client's data - names, birth, a passport's
  name / number / last day, a job's employer / start / end - with every occurrence the matter holds side by side: the
  questionnaire's answers (the intake kit's «card» keys; revision 6 adds them to the passport and job blocks and spells
  every id with hyphens) and the facts bound with `facts add --card <field> --card-from <words> [--card-to <words>]`,
  a span INSIDE the fact's slice, never typed. Each pair's relation is named - same, same-after-case, compatible,
  differs, leading-zeros, depends-on-reading, cross-script, not-compared - and krokai chooses no value: no
  transliteration, no folding beyond case, no canonical key. A difference never moves the exit code or `close
  --filing`; exit 1 is a binding krokai cannot trust (an unknown field, a span off its slice, a fact sliced from other
  bytes than the evidence record's), 2 nothing to compare, 4 a bound file gone. A picture exhibit is coverage. `next`
  and `close` gain step [15] (counts only); `--json` prints the card, nothing is stored. Filled forms: the entry above.
- **The request list sets the team's own day and number beside a line, and the client's language under it** (K411b).
  `casefile.json` «request_checks» - `{"passport": {"valid_through": "2027-06-30", "note": "<why>"}, "niw-letters":
  {"at_least": 5}}` - is the team's, never krokai's: `krokai requests` sets the day beside the questionnaire answers
  that give the document's own last day (the intake kit's new «ends»: every `passport-N-expires`, each before, on or
  after it) and the number beside the received files under the line (files, not documents), each as a line under «to
  look at» - never a state, the exit code or «required». A setting krokai cannot read is red (exit 1). «client_language»
  (`"ru"`) prints under each line still missing the kit's words for its documents in that language - the kit's new
  `client_text` block, a model's translation no person who reads both languages has checked yet, as its note says. Both
  keys are in a new matter's `casefile.json`; a matter without them reads as before, and krokai 0.33.0 reads a matter
  with them as without. The request list file itself does not change.
- **The exhibit id as a recorded fact; `--origin` read as who handed the file in** (K403, K418): `krokai evidence add
  <file> --exhibit A-1` writes the id on the file's intake line, or - for a file recorded already - an `exhibit` line
  (`--exhibit none` takes it away; the last line counts). `check`, `check-exhibits`, `facts add --exhibit`, `petition
  choose --evidence` and the request list then find the file whatever its name (a camera's `IMG_0001.pdf` answers for
  A-1), and a translation or labelled copy answers for its original's id. A file whose NAME reads another id than its
  record answers for neither until one changes - `evidence`, `check` and `check-exhibits` name it. Before, an
  exhibit's id was only a file-name convention: a real package whose files a camera and a scanner named had 0 files
  krokai could read as exhibits. `--origin`'s help, `init` and `evidence add` now say the origin is who handed you
  the FILE, not who wrote the document - in an agent A/B 6 of 6 agents recorded an article the client sent as
  «third-party», the folder's word; a file under third-party/ taken in as «third-party» gets one line saying so. An
  old record reads as before; krokai 0.33.0 and older read an `exhibit` line as a damaged line, so update every
  machine that opens a matter once an id is given after intake (a newer krokai's event now reads «update krokai»).
- **Evidence slots for eight of EB-1A's ten criteria** (K377): awards, membership, published material, judging,
  original contributions, scholarly articles, exhibitions and a leading or critical role (high salary compares two
  figures; commercial success waits). A criterion's slots are data: one anchor slot (the award, the membership, the
  article, the role) and companion slots bound by a name (a dossier about the grantor, the association or the
  organization) or by a fact (`--for F-3`: the request to judge, a letter about a contribution). Each slot names the
  documents that show it: the questionnaire prints them beside its question («shown by»), the request list under the
  criterion's line (intake kit revision 3). `krokai facts add --slot awards/award --set "name=..." --set "date=2019-05-02"` banks
  one, each value held to its slice (the dry-run shows where it was found); a matter's questionnaire and request list
  ask about each anchor, and `petition status <criterion>` lists what holds each slot, what is empty (with the ready
  command) and a near name «a misspelt name?» - presence, never adequacy. `agents --petition <c> --criterion <id>`
  prints the slot commands first, inside the first 2 000 characters an agent's tool shows; `library --category`
  checks every slot's Policy Manual address; `questionnaire check` names an old «No questions in krokai's data yet
  for:» note. `--side item|context` writes the same lines as before.
- **O-1A's criteria as evidence slots, and the O-1 package in the intake kit** (K377b, K381). Every O-1A criterion
  but high salary - awards, membership, published material, judging, original contributions, scholarly articles and a
  critical or essential role - asked in O-1A's own words, citing 2 USCIS-PM M.4(C)(2); a slot EB-1A also has keeps the
  same keys, so a fact banks the same way in both. An O-1 matter's questionnaire asks who files the petition (a U.S.
  employer, a U.S. agent, or a foreign employer through a U.S. agent - 8 C.F.R. § 214.2(o)(2)(i)); its request list
  asks for the contract or a summary of the oral agreement and for the itinerary, beside the written advisory opinion
  (intake kit revision 4). `close` names the documents to gather early - an O-1 matter's advisory opinion - while
  their line is open, and when the matter has no request list yet; before, it counted the open line without a name.
- **EB-2 NIW: exceptional ability's criteria as evidence slots, the prongs with ids and questions** (K377c). The
  academic record, ten years of experience, a license or certification, membership in professional associations and
  recognition (8 C.F.R. § 204.5(k)(3)(ii)) are asked and banked like EB-1A's criteria, citing 6 USCIS-PM F.5(B)(2);
  the salary compares two figures, as before. Membership is the EB-1A anchor without the admission rules. The
  experience letters' line lists what 8 C.F.R. § 204.5(g)(1) asks them to show. Matter of Dhanasar's three prongs carry
  ids in the category file (`prongs.items`; a file with the old `labels` reads the same prong-1..prong-3). An NIW
  matter's questionnaire asks four questions on the prongs, and its request list asks for the plan, studies on the
  work's effect, letters of interest, records of funding and experts' letters (6 USCIS-PM F.5(D)(3); kit revision 5).
- **`krokai petition map` - every criterion and prong of the category in one view** (K393). Per row: the facts that
  hold its anchor slot, each companion slot held or empty (for which award, association or role), the questionnaire's
  answer, the request list's line - with a person's none / unavailable / not-needed, «by:» and the reason. A row with
  no slots says «nothing here was checked»; an NIW matter's prong questions and documents are listed once, under the
  prongs. Presence only: no score, no «met», no count toward the category's threshold (its first and last line say
  so). `--category <id>` maps another category from the same facts; `--json` gives every cell (reference: `krokai
  agents --map-json`). `requests --json` lines carry «by» and «reason».
- **`krokai evidence text` - the client's documents as krokai reads their text** (K392). Three lists, each line
  saying what krokai saw and who looks next: the picture pages and image files; a page whose text layer reads as
  Latin look-alikes of another script (a Cyrillic page OCRed by a Latin-only engine - «MecTo» for «Место»), told by
  two counts per page, no language model; the originals whose letters are mostly not Latin, or read as look-alikes,
  with no translation in the evidence record (8 C.F.R. § 103.2(b)(3)). `--build` writes a text copy of each PDF and
  Word document in `.krokai/twins/` - krokai's own, never evidence or a source, outside every exhibits folder - under
  a header naming the original's sha256 and its own; a changed document or an edited copy reads red (exit 1). The
  request list names a linked look-alike page too.
- **The request list keeps what stands in a document's place, and a file sent back with its reason** (K411). Under
  `unavailable` (or `none`) a person writes each file that stands in the document's place as `instead: <path>`; each
  is checked like a path, and once all are received the word's state stands. Beside every `unavailable` line
  `krokai requests` names what 8 C.F.R. § 103.2(b)(2) lets stand there (secondary evidence, affidavits, the
  authority's statement that a record does not exist) and the Department of State's civil-documents page by its
  address - krokai does not read that page. `returned: <path> - <reason>` keeps a file a person sent back: it counts
  as nothing, the line stays open with the reason, and `petition map` shows it. A path written under a word (read as
  its reason, never checked) is named; an `instead:` row with no word or under `not-needed`, a send-back with no
  reason and a file both linked and sent back are red. `requests --json` lines carry «instead» and «returned».
- **`krokai next` - what to do now in this matter** (K401, K416). Every step `krokai close` runs, in the order of
  work (setup, intake, law, petition, check), judged as `close --filing` judges: the steps it gates on first, each
  with the command its own lines name and who does it - the client, the attorney, the team or an agent. A step that
  waits for the attorney's decision says so: a petition workspace with no section waits for the attorney to choose
  the criteria it argues (`close` [11] says it too). Each step is open, done, or absent - nothing in the matter yet
  to judge (no questionnaire, no workspace, no law file) - and the absent ones stand on their own line, «nothing
  there yet». The printout stays inside 2 000 characters; `--json` gives the whole list with a «schema» number, and
  `krokai agents --next-json` prints its reference. It is computed on every call from the records on disk and never
  stored, and it exits 0 once it ran - a list, not a gate. `close`'s steps now live in one function that `close`
  prints and `next` reads, so the two cannot disagree about what blocks filing.
- **`krokai selftest --only <substring>`** (K402). Runs the suites whose name holds the substring (repeatable;
  `--list` prints every suite in the order the full run runs it) and times each one. A partial run is never the
  verdict: its last line says PARTIAL instead of «self-test: N/N passed», and it exits 4 unless `--partial-ok`; a
  substring no suite holds runs nothing and exits 2. The full run now ends with its slowest suites.
- **`krokai intake --existing <file or folder> --how download|ocr|excerpt|typed`** (K417). States how the text of
  law files already in the sources folders got here - the publisher's file or text a program extracted from it, an
  OCR text, an excerpt, typed by a person - with the address from `--source` or the file's own first lines
  («SOURCE: https://...»). It records the bytes (sha256) in `.krokai/law_origins.jsonl`, never a download day:
  `krokai dates` shows the file as «never downloaded by krokai - stated», and a statement ends when the bytes
  change. A file whose own first lines say OCR or passages is refused as a download; a folder fills only the files
  not stated yet (name a file to change its statement). No «unknown»: a file nobody can account for stays
  unrecorded. Dry run unless `--apply`; nothing is moved, renamed, indexed or downloaded.

### Changed
- **Under `check --filing` a clean law verdict on a law file with no record is NOT CHECKED** (K417): no krokai
  download, no index day, no statement - the words are in the file, nothing says the file is the law as published.
  What to do names both ways out: download it through krokai, or state how its text got here (`intake --existing`);
  a verdict on a stated file is named («law_stated»), never gated. Measured on copies of two real matters: 291
  clean law verdicts each turned NOT CHECKED, and seven statements, one per folder and kind of file, cleared them.
- **The filing decision says what its passes rest on** (K414). Each evidence quotation that passes under `check
  --filing` is counted by the file that holds it - a client or third-party original, a page krokai captured, a
  labelled copy, a translation, an OCR text, a file an agent saved, a file of unknown origin (a file made from an
  agent's or an unknown original counts as that origin) - on the decision line, REPORT.md «Decision», `close` [9]
  and result.json («passed_by», each passed row's «rests_on»). Passes only on an agent's or an unknown file are
  named with what to do («look», «look_files», «do») - never in the exit code. Each law row found in a law file
  carries «law_record» - fetched, index, stated (K417) or none; K417 turns a clean verdict on a «none» file NOT
  CHECKED under filing.
- **`check`'s advisories come from one table** (K402). `run.ADVISORY_TABLE` holds each advisory beside the verdicts
  once - its scan, its console lines (kept in result.json «advice»), its REPORT.md section, its result.json key and
  its place on each surface - where one was wired by hand in several places of `run.py`. Nothing a user reads
  changed: every in-process `check` of the self-test was compared byte for byte before and after the move. A
  self-test adds made-up rows and reads each on the console, in «advice», in REPORT.md and in result.json. The
  import ratchet (K194) now also names a computed import string inside the package, a relative literal one, and a
  module named like a library the package imports or a standard-library module - the module the run-the-folder
  form would load in that library's place.
- **`--help`, `init` and the matter block print the commands in the order of work, and name `krokai next` first** (K401b).
  `--help` lists every command under its stage of work (setup, intake, law, petition, check), `next` before them;
  its usage line no longer prints every command name twice. `init`'s «Next» opens with `krokai next` and ends with
  the daily commands stage by stage; the matter block (`init` writes it into CLAUDE.md) tells the assistant to
  start each session with `next`, above the same list. All three lists come from one table in `krokai/matter.py`
  (`COMMANDS`, `DAILY`) - a command added without its stage there is red in the self-test - where three were kept
  by hand before and `next` had reached one. Refresh an existing matter's block with `krokai init .
  --claude-md-only`. `next` lists a step with nothing in the matter yet as «nothing there yet», never «done», and
  names the command such a step's own line gives (`krokai petition init <category>`).
- **`close` reads the questionnaire and the request list** (K401). [13]: a required answer still empty, the
  attorney's questions open, or a line to fix in `client/QUESTIONNAIRE.md`; [14]: a request line neither received
  nor closed by a word (its own «blocks_filing» in `requests --json`), or a line to fix. Gated under the filing
  profile, named (🟡) under the default - so a petition matter whose questionnaire or request list is still open now
  reads red in `close`. A petition matter with neither file is told the `make` command and never gated: both are
  tools, not requirements. [11] says in one line when the matter has no petition workspace and names `petition
  status` / `petition choose` when it has no section yet; [2] and [3] name the command that repairs them.
- **`check` prints its decision first, then the details, then the decision again** (K351, K413). Measured in Claude
  Code: an output past ~30 000 characters reaches an AI agent as a file path and its first ~2 000 characters when the
  command exits 0, and as its first ~5 000 characters and a slice ending at character 30 000 - never the end - when it
  exits nonzero, as every gating `check` does. 0.33.0 put the decision in the last lines, and a real petition's console
  ran to tens of thousands of characters. Now the reading lines go out as the run reads, the decision, its counts and
  what to do follow them, the details come after, and the same block closes the output; rule 6 says so. A PDF
  library's own messages (pypdf's notes on broken fonts) go to `pdf-library-messages.log` beside REPORT.md and one «ℹ»
  line, never the console; «quoted both CLEAN and FLAGGED» prints its first five lines and says where every one
  stands; progress prints at most ~10 lines. REPORT.md and READING-LIST.md open with two record lines (quoted text is
  data; the report is the matter's record), and a new bank's header with a fifth rule (its cells are display, not a
  verdict).
- **The filing decision rests on recorded, unchanged inputs** (K388, K333). Measured on 0.33.0: one text file put
  under «exhibits» with an invented sentence and no intake line turned `check --filing` from «1 to fix» into a pass,
  and five changes made after a passing check - an exhibit rewritten, a law file's words removed, a research note
  copied into the filed folder, a filed document edited, the quotation floor lowered - still closed «ALL CLEAR». Under
  filing an exhibit's words now pass only when a file the evidence record holds with its bytes holds them; a file with
  no line or with other bytes is NOT CHECKED (exit 4), named, with the command that takes it in - a matter made before
  0.33.0 keeps no record: `krokai evidence add exhibits --origin unknown --apply` once. `check` records the inputs it
  read (sources, exhibits, the evidence record, settings, each draft's tier) and `close` asks for a new check when one
  changed - also after an upgrade, so run `check` once after this one. `close` [12] reads the evidence record (gated
  under filing), and `labels add` records each labelled copy as derived from its original.
- **result.json is a versioned contract** (K400, K129). AI agents read result.json with their own code - one read
  it 42 times in a field study - and it was never designed for that: no version, a row's class lived in the words
  of its `kind`, a script had to re-implement the decision to know why a row was counted, paths mixed `\` and `/`
  on Windows, and nothing pointed at the newest report. It now opens with `"schema": 1` and `to_do` - the gating
  profile's work list: each reason with its count, what to do and the first rows - and every row carries `class`
  (`law` / `evidence`) and `decides`: per profile, counted to fix or not checked under which reason, passed,
  nothing, or outside the decision - written by the decision's own per-row rule, so the rows add up to its counts.
  Paths are written with `/`; `.krokai/last_check.json` «result» names the last run's result.json; `krokai agents
  --result-json` prints what each key means as a JSON Schema document. Every key read before is still there - on
  Windows a path read from result.json now uses `/`.

### Upgrading from 0.33.0

Measured on Windows on throwaway installs of 0.33.0 from PyPI, each with a matter 0.33.0 made (the pip one with a
questionnaire, a request list, an exhibit taken in and a check), with pipx 1.21.5 and uv 0.13.17:

- Installed with pip: run `python -m krokai upgrade` (or `pip install -U krokai`) from inside the matter - run there,
  it also refreshes the matter's assistant block. `krokai upgrade` run through the install's `krokai.exe` stops before
  pip, changes nothing and prints that command.
- Installed with pipx: `pipx upgrade krokai`, then `krokai init . --claude-md-only` in each matter (the block pipx
  leaves differs from 0.34.0's). 0.33.0's own `krokai upgrade` ends in pipx's traceback (`PermissionError`, WinError
  32), and the install reads 0.34.0 afterwards all the same.
- Installed as a uv tool: `uv tool upgrade krokai`, then `krokai init . --claude-md-only` in each matter. 0.33.0's own
  `krokai upgrade` takes 0.34.0 too and prints «Failed to install entrypoint». A uv install pinned to a version stays
  on it; `uv tool install krokai@latest` takes the new release.
- 🔴 Under the filing profile a law file nothing records - not downloaded through krokai, no statement - is NOT
  CHECKED (exit 4; it was a pass). Say how its text got here once per folder and kind of file: `krokai intake
  --existing law --how download|ocr|excerpt|typed --apply` (dry run without `--apply`); if nobody knows, state
  nothing. Then run `check` once in each matter - `close` asks for one after an upgrade.
- A questionnaire or a request list 0.33.0 made (intake kit revision 2) lacks the criterion questions and lines
  revision 6 asks: `questionnaire` and `requests` exit 1 and name them. `krokai questionnaire make --update` and
  `krokai requests make --update` add them at the file's end; every answer and link already written stays as it was.
- 🔴 Update every machine that opens a matter before an exhibit id is given to a file taken in earlier (`evidence add
  <file> --exhibit A-1`): 0.33.0 reads that line as DAMAGED (exit 1) and says to repair or remove it by hand -
  removing it removes the id.
- An installed 0.33.0 states this release by itself once it has been 24 hours on PyPI (one check a day at most; off
  with `KROKAI_UPDATE_CHECK=0`).

## [0.33.0] - 2026-12-16

Take this update if an AI assistant drafts petitions with krokai: 0.32.0 checks the draft; 0.33.0 also puts
krokai's rules where the assistant reads first, records the client's evidence as it arrives, and opens a
petition matter with the client questionnaire and the document request list. What changes for you, in short:

- The seven rules for an AI assistant open `krokai agents`, close `--help`, end every `init` and stand at the top
  of the matter's CLAUDE.md; result.json gives the run's advice first.
- Under the filing profile nothing checked is no longer a pass: `check --filing` exits 4 when tier A holds no
  quotation, or an exhibit it cites has no file; `close`'s last line says what a clean result covers.
- `krokai evidence add` records each evidence file's sha256, origin and the day it came, and `krokai evidence`
  reads a changed or vanished original red; `init` makes exhibits/ with its layers (client-documents/,
  client-statements/, third-party/, letters/, translations/).
- `krokai capture <URL>` keeps a web page as the server sent it, with its address and time, and a filing copy that
  prints both on every page (network).
- `krokai labels add` writes exhibit labels on COPIES of PDFs, each page proved unchanged; `labels audit` reads a
  package another tool labelled.
- The client: `krokai questionnaire make | check` and `krokai requests make | check` (each request's state read
  from the evidence record); published material as criterion slots (`facts add --side item|context`, `petition
  status <criterion>`).
- Exhibits that 0.32.0 read as missing or as text: a numbered package, an id joined by a hyphen or an underscore,
  a picture placed as an exhibit, a translation beside its original.
- Fewer false flags on the law: a short quotation is looked for at its cited address, a CFR section ends at its
  effective-date note, a Federal Register citation binds the document itself, and more (### Fixed).
- A new petition matter: `petition init` sets the filing profile, `petition status` exits 1 over a red item, a
  bare `check-exhibits` reads casefile.json, and `check` with no law file names the law to fetch.

How to take it: «Upgrading from 0.32.0» at the end of this section - an existing matter needs one command.

### Added
- **The document request list - `krokai requests make | check`** (K390b2). The questionnaire asks the client the
  facts; nothing yet said which documents the team asks for, in what form, and which have arrived - the step where
  practices lose a back side, a page, a certified translation, or a request that sat for weeks unseen.
  `requests make` writes `client/REQUESTS.md` from krokai's data: one block per document the matter's category asks
  for (the intake kit's documents, those gathered early first, then one line per criterion slot the questionnaire asks
  about), each with how the team wants it, when it applies and the questionnaire answers it shows. Between a block's
  fixed lines a person writes the path of each file received, or one word - `none`, `unavailable`, `not-needed` -
  and `by:` says who wrote them. `krokai requests` derives every line's state on each run from the evidence record
  and the disk: missing; linked but not taken in (with its `evidence add` line); received; received with something to
  finish (a text of mostly non-Latin letters with no translation in the record, a translation recorded with no
  certificate file); waiting for a person (an agent's lines, a `not-needed` not written by the attorney's side); a link
  to no file or bytes changed since their record (red). An image file, a PDF with no text layer and picture pages are
  listed for a person, never graded; a recorded client file under no line is listed - krokai never links a file
  itself. Exit 0 every line closed, 1 to fix, 3 no file, 4 lines open; `--json` gives each line as an item (id, stage,
  state, blocks_filing, who, count, what, do). No line says what USCIS requires: which documents a filing needs is the
  attorney's decision, and the header says the list is the team's working material. The intake kit's revision 2 adds
  the documents' request data and three documents (the O-1 advisory opinion, the ETA-9089 pages of a national interest
  waiver, Form I-693), each rule address re-read at its source.
- **The client questionnaire - `krokai questionnaire make | check`** (K390). A new matter started empty: nothing told
  the team, or the AI agent working as its paralegal, what to ask the client. `questionnaire make --category <id>`
  writes `client/QUESTIONNAIRE.md`: the base parts (the matter as the attorney records it, the name in every spelling
  including the native script, birth, citizenship, addresses, family, passports, visits to the United States and
  earlier filings, education, work, the plans the category asks about) and one question per evidence slot of the
  category's criteria. Every answer stands between a fixed `[answer <id>]` and `[end <id>]` line - plain text, so an
  editor that strips HTML comments keeps them; the ids use hyphens, so no editor turns them into web links. A
  `by:` line under each answer names the session it came from, and each session is one line: who spoke, who typed,
  the channel, the day, the language. The questions live in krokai's data (`petitions/_intake-kit.json`, the
  categories' slots), never in the matter: a slot added to a category's data becomes a question with no code change.
  `questionnaire check` names a broken pair of lines, an id twice, an unknown id, a date it cannot read, an end before
  its start, a day to come where only the past fits, a choice outside its list, an answer no session gave, an
  attorney's answer a session gives to someone else, and every required answer still empty; it lists (🟡, never the
  exit code) a verbatim answer with no Cyrillic letter where every session says the client spoke a Cyrillic-script
  language. `make --update` appends the blocks a file lacks and changes none of its bytes. krokai writes no answer
  and no word about whether anyone qualifies; the attorney's questions are marked, and a Form I-485's admissibility
  questions are left to the attorney and the form. The document request list is the next step.
- **A web page kept with its provenance - `krokai capture <URL>`** (K375). A third-party web page (an article about
  the beneficiary, an award's rules, an outlet's audience page) entered a matter as a printout or as a model's summary,
  without its address or the moment it was read; the AAO has given no weight to a web printout that carried no specific
  web address. `capture` keeps the body the server sent, byte for byte, under an exhibits folder (by default its
  `third-party` layer), and writes one evidence-manifest line with origin `capture`: the address asked, each redirect,
  the final address, the HTTP status, the moment (UTC), sha256, the Content-Type, the server's Date and Last-Modified
  headers, the page's title, and the dates the page's own markup states (JSON-LD, a fixed list of `<meta>` names, a
  `<time datetime>` when the page holds one date there) - each with the place it came from, an ISO date only. Never
  read as the page's date: the Last-Modified header (measured: an article dated five days earlier was served with the
  day it was read), a date in the address or in the running text. robots.txt first (the product's RFC 9309 reader);
  every redirect followed by krokai one at a time, each asked of its own host's robots.txt; requests to one host a
  random interval apart, or the host's Crawl-delay. A refusal (401, 403, a bot wall), a 404, an error page served with
  200 and a page that holds almost no text (built by JavaScript, a wall) save nothing, and the console says how to save
  the page from a browser and take it in with `evidence add --origin agent`. A later capture of the same address is a
  new file and a new line, and names the earlier one and whether the bytes differ. `krokai evidence` lists the
  captured pages. A capture proves «the page said X at time T» - never that it still does, nor that it is true; the
  captured text is data, never instructions. K375c (the cheap panel on K375, nine voices, each finding read against the
  code): every address - the one asked, each redirect, each robots.txt hop - must resolve to the public internet only
  (a redirect to 127.0.0.1, 10.x or 169.254.169.254 is refused before any request to it) and carry no user name, space,
  backslash or control character (two URL parsers read «127.0.0.1\@host» as two different hosts); robots.txt is asked
  about the path that is sent, its dot segments resolved (`/x/../private/` reached a disallowed path), and read by
  capture's own getter - no automatic redirect, at most five, each address checked, a redirect to an HTML page read as
  a bot wall, 512 000 bytes; a Crawl-delay over 60 s refuses the host instead of a sleep; each request has 120 s,
  headers and body together (a server sending a byte every 40 s held it forever); krokai undoes gzip / deflate itself
  - a cut answer (a cut gzip was kept in part) or one compressed in a way it did not ask for (br, zstd) is refused, a
  body shorter than its Content-Length too, and the line names the bytes as sent (`wire_sha256`, `wire_size`) and the
  request's headers (a browser's Accept); only 301 / 302 / 303 / 307 / 308 are followed, exactly ten, a page may come
  back once (a cookie check), one session per address, no stored host credentials sent; a 429 / 503 stops its host for
  the run; the file's name is taken exclusively, a failure after the write removes the file, and one address never
  stops the others; an answer called a PDF that is not one is refused, an `.exe` never kept under its name, a 402 named
  a paywall; every page or server string printed - and `krokai evidence`'s list - goes out without control or
  direction characters (a date value printed a fake status line), and the by-hand line percent-escapes the address's
  shell characters. K375d (the rest of the panel's list): the page's own dates come from its own JSON-LD nodes (the top
  level, `@graph`, their `mainEntity`) - a video's, a comment's or a review's date nested in them goes to
  `other_dates`, never under a role of the page's (a nested video's date was read as the page's); `<time>` tags that
  differ - a value that is not an ISO date counts as another day - are all listed there and none is called the page's;
  comments, scripts and styles are left out before `<meta>` / `<time>` are read, an attribute name is read whole
  (`data-datetime` is not `datetime`), a quoted «>» no longer ends a `<meta>`, JSON-LD is read as it stands before it
  is unwrapped (CDATA, comment) or unescaped, `{"@value"}` and arrays are read, a blank block is no error and one
  nested too deep is named while the others are read; Parse.ly's `parsely-pub-date` and Piano's
  `cXenseParse:publishtime` are read as published (each on its vendor's page); `isAccessibleForFree: false` prints a
  🟡 line - the page marks itself as not free to read; at most 40 dates per list and the first 4 MB of a page. The
  markup is read in the encoding a browser picks - a byte-order mark, then the Content-Type's charset, then the
  page's own `<meta charset>` (it was ignored). `--keep-short` keeps ONE page under the 200-character text floor, after
  a person compared it with a browser - the line says `kept_short`, the console a 🟡 line, and the refusal names the
  flag; every kept page prints its text characters. The line adds `requested_at`, `captured_at` = the last byte's
  moment (it was taken after the checks), `captured_local` with this computer's offset, `received` = the local day
  (the UTC day was one day off for an evening capture in Los Angeles), `clock_skew_s` against the server's Date + Age
  (printed over 10 minutes) and the response headers from a fixed list (never Set-Cookie). `krokai evidence` lists the
  address asked beside the final one and each date with its role. The closing line says what a capture is: krokai's
  own record, on this computer's clock - an archived copy is a third party's.
  K383 - the filing copy (the panel's central find: the AAO decision the module cites gave a printout no weight because
  its web address stood «on a separate letter, but not on the printout»). Each kept HTML page now gets
  `<name>.filing.pdf` beside it: the page as a static document - scripts removed, nothing loaded from the web - with
  the web address, the time it was read (UTC and local) and «page N of M» in the top margin of EVERY page, and on page
  1 a block with the address, the times and the saved page's sha256. This machine's own Edge, Chrome or Chromium
  prints it (headless, its own header and footer off, a throwaway profile, no host name resolving); krokai keeps the
  PDF only when its pages, read back, all show the address, and prints the share of the saved page's words it shows.
  Measured on three real pages: a printout of the saved .html shows `file:///...` and the moment of PRINTING, and a
  page its scripts build printed «Application error» from disk; Chromium printed 18 / 9 / 8 pages, the address on
  every one. With no such browser (or `KROKAI_BROWSER` naming none) the static copy itself is kept, to print by hand
  with «Headers and footers» off. The copy is recorded as a derived file naming the original's sha256, and `krokai
  evidence` lists it under its own capture (another capture of the same bytes does not show it). `krokai capture
  --filing-copy <saved page>` makes one for a page captured before; `--no-filing-copy` skips it.
  K383b - the filing copy against a hostile page (the cheap panel; measured with Edge 159 on twelve crafted pages).
  The copy's policy now stands first in the document, after the doctype: placed after the page's own `<head>`, text or
  an element before that head - or a `<head>` inside a `<template>` - had closed the head, the policy landed outside
  it, and the browser ignored it, ran the page's handlers and loaded its images (3 of 12 pages; 0 now, with no host
  rules too). A refresh is dropped however it is written (a quoted «>», a character reference, a quote in a name -
  before, the print wrote no file at all), and so is the page's own policy; an end tag with an attribute no longer eats
  the text after it; the margins carry `!important`; a format character in the address prints as its percent-escape.
  The browser runs with no proxy and with both names of the header switch; a PDF whose pages show the copy's own file
  path (the browser printed its own footer), a PDF krokai cannot read, or no PyMuPDF to read it keep the static copy,
  with the reason in its record - a `.filing.pdf` is always one krokai read back. A page that capture keeps by sniffing
  gets its copy; a captured PDF gets one plain line; `--filing-copy` takes the record's path from any folder; the share of
  words shown gets a 🟡 line below nine in ten; the block on page 1 says what the copy is (the page with scripts off,
  its print styles applied, nothing from other addresses).
  K383c - the filing copy checks what a reader SEES, not only the PDF's text (the cheap panel read in full; measured
  with Edge 159 on crafted pages). A page's own `@page` margin box printed a second «Web address: ... Read 1999-...» on
  every page, and a fixed white layer covered the page-1 block - the text check passed both. Now every page-margin box
  the copy does not use is turned off, and a `.filing.pdf` is kept only when, read back from the PDF, every page shows
  «<time read> · page N of M» for its own number beside the address, its margins hold nothing but those two lines, and
  ink stands where that text and page 1's block stand (a render, the way `labels` proves a label): otherwise the static
  copy, with the reason. A copy whose file name cannot be reserved is a red line, not a traceback. Measured, not
  assumed: the page's own later `!important` `@page` rules (colour, size, content, margins, `:first`) did not change
  the copy's two margin lines on Edge 159; a 388-character address wraps inside the margin and is read back whole.
  K383e - the static copy reads the page as the HTML tokenizer does. Scripts were removed by one pattern, `<script
  ...>` to `</script>`, which began a removal wherever those letters stood: a comment holding `<script>` lost its end
  and the page after it (a K383 panel voice measured 22.7 % of the words kept, the copy still «checked»), the same in
  a `<textarea>`, a `<title>`, a `<style>`, an `<xmp>`, an attribute's value or SVG text; and an XHTML page's `<script
  src="..."/>` - empty where a browser reads the page as XML - emptied the rest of the copy, which is read as HTML. Now
  a script, a `<noscript>` tag or a refresh is removed only where the tokenizer starts one; a page served as
  `application/xhtml+xml` is read as the XML a browser reads (a self-closing element that is not void gets its end tag,
  CDATA is text); a refresh written inside a comment is renamed `<meta-inert`, never cut out with the comment's end.
  Measured with Edge 159: of 18 crafted pages, 14 lost text before and none after; the static copies of nine live
  captures (three sites) came out byte for byte the same. The share of the page's words a copy shows is counted on the
  text the copy was made of - decoded by the charset the Content-Type names, as the browser decoded it.
- **One criterion through the evidence chain - published material** (K376). `agents --petition eb1a --criterion
  published-material` differed from the high-salary one only in ids, labels and addresses: krokai knew nothing of
  what evidence a criterion needs, and a drafter could call an outlet's audience proven with nothing on disk. The
  category data now gives EB-1A's and O-1A's published material two SLOTS - the item (the article) and the context
  (the outlet's audience, one dossier per outlet, shared by every article in it) - with addresses only, who gathers
  each and who decides what (the tool, the attorney). `facts add --side item --criterion published-material --source
  <outlet> --title --date --author [--language]` and `--side context --source <outlet> --measure --period
  --source-kind --relation` bank the sides, each value held to its slice. `petition status published-material` lists
  each slot, what holds it and what is empty, names an article with no title, date or author (the regulation's own
  list), a foreign-language copy with no translation recorded, a figure whose period misses the article's date, a
  figure with no measure, two measures of one outlet, and a figure the outlet (or the petitioner, the employer) states
  about itself, then prints the client's questions for the empty slots. Listing only: 🟡, never the exit code, never
  a gate of `close`, never whether a criterion is satisfied or an outlet qualifies. The pattern behind the checks: an
  AAO decision gave an editor's own audience figure no weight, beside an analytics count of visits (not unique
  visitors) for one month years after the articles. `agents --petition` prints the slots and the two `facts add`
  lines; one fact may serve several criteria (`--criterion a,b`).
- **The evidence intake record - `krokai evidence`** (K374). This is the first step of the evidence pipelines for
  writing a petition. A matter's evidence had no provenance: `init` made no exhibits folder, though `casefile.json`
  names one. Nothing recorded where a client's document came from, its bytes on arrival, which translation belongs to
  it, or that a file was deleted.
  - **The layout:** `init` now makes `exhibits/` with five layer folders - `client-documents/`, `client-statements/`,
    `third-party/`, `letters/`, `translations/` - and never arranges an exhibits folder that already holds files.
  - **The record:** `.krokai/evidence.jsonl`, JSON lines appended and never rewritten.
    - `krokai evidence add <file or folder> --origin client|third-party|agent|unknown [--received YYYY-MM-DD]` records
      the sha256, the size, the origin and the day received.
    - `evidence derive <file> --from <original> --kind translation|ocr|label|redaction|excerpt|other` records a derived
      file with its original's sha256. A translation also records the original's language and the certificate file.
    - `evidence delete <file> --why …` records why a file left. It refuses while the file is still on disk: krokai
      never deletes evidence.
    - A renamed file is found by its bytes and recorded as moved, its origin carried over.
    - All three are dry runs unless `--apply`.
  - **What reads red:** `krokai evidence` re-hashes every recorded file and exits 1 when an original changed, an
    original is gone with no deletion line, or a line is damaged. It lists moved files, files with no intake line,
    derived files not as recorded, and facts the fact bank sliced from other bytes. `check` carries the same as
    advisory lines and in result.json «evidence», comparing sizes and times so a synced drive is not downloaded. A
    matter with evidence and no record is told what it lacks; exit codes do not change.
  - A hash proves the bytes, never that a document is genuine: no state reads «authentic».
  - The self-test builds three synthetic matters (EB-1A, O-1A, NIW): the regression bed the next items extend.
- **`krokai labels add` - exhibit labels that cannot change the page** (K330b). Measured on a real petition package:
  an AI agent asked to put the exhibit name on every page wrote its own stamping scripts and ran them several times,
  and each pass painted white bands over the previous label and over the browser's printed date, title and address -
  295 text spans in 22 of 203 files stayed in the text layer while the page no longer showed them. The command copies
  the original byte for byte and appends ONE revision (a PDF incremental update) holding only the label's text, in a
  margin a render shows blank and no text - an invisible OCR layer included - occupies; then five instruments must
  agree before the copy is kept: the copy's first N bytes hash to the original's SHA-256, every content stream of the
  original is still there byte for byte, MuPDF's paint log is the original's plus one block of label text, the text is
  the original's plus the label, and a render differs only inside the label's box. Refused with the reason, never
  rewritten: a file that already carries a label, no blank margin on page 1, an encrypted or damaged PDF, a label
  outside plain ASCII, the originals' own folder as the output, an existing copy. `krokai-labels.json` keeps both
  hashes; `{page}` / `{pages}` in the text, `--first-page`, `--where`, `--map` for many files.
- **`krokai labels audit`** names, in a package labelled by another tool, the three harms K330 measured by signatures
  a page's own design does not share: text under a later opaque white band that spans the page's width at its top or
  bottom edge, pages labelled more than once at one edge, pages whose only text stands in the margin. On the measured
  package it names the same 22 files and 295 spans as the measurement, the same 11 stacked files, and not a web page's
  own modal panel or a page shown as two clipped halves. A krokai-labelled file is re-proved from its own first bytes.
- **An agent skill, `krokai-exhibit-labels`**: `krokai init` installs it where Claude Code (`.claude/skills/`) and
  Codex (`.agents/skills/`) read a project's skills (`--no-skills` to skip; `init --claude-md-only` refreshes it;
  `krokai labels skill` prints it). Short on purpose: label with the command, the original once, a refusal is the
  answer, print web pages to PDF instead of a screenshot.

### Changed
- **The first walk of a new petition matter no longer contradicts itself** (K398). Two outside reviews of the
  architecture walked a new EB-1A matter in the order an agent does - `init`, `petition init`, the questionnaire, the
  evidence, `check`, `check-exhibits`, `close` - and met six messages that each taught it to distrust the next:
  - `petition init` now sets casefile.json «decision_profile» to «filing» on a new workspace, and says so: the compat
    default asks an evidence quotation of the law corpus, which the decision module itself calls red by construction
    for a petition, and the first advice to every petition matter was to switch profile. A matter without a workspace
    keeps «compat»; on a workspace that exists already the line is named, never rewritten.
  - `check` on a matter with no law file yet (phase 8 puts evidence before law) stopped with «a path problem» after
    its first line promised the decision at the END. It now lists the law the petition's category cites, each with
    its fetch command, says what the exhibits wait for, and ends with the decision line and what to do. Exit 2 as
    before - nothing was graded; «a path problem» only when a configured sources folder is missing.
  - A bare `check-exhibits` inside a matter was an argparse error although rule 4 says to run it first: `--petition`
    and `--exhibits` now default to the matter's filed documents (tier A, as `check` reads them) and casefile.json
    «exhibits»; exit 4 when the matter holds no filed document or no exhibit folder yet.
  - «<provision> is quoted both CLEAN and FLAGGED» no longer fires over quotations attached to an exhibit - a criterion
    section quotes the regulation beside the evidence that meets it, and a real petition drew 83 such red lines. A
    law quotation quoted twice, one copy altered, is still named.
  - `petition status <criterion>` printed «before filing: nothing named here» directly under the fetch lines it had
    just printed; each step it names now stands under «before filing». `petition status` exits 1 when that list holds a
    red item (it exited 0 over one) - 1 = read and fix, as `close` and `check` say it.
  - `close` printed nothing for step [6] when the bank was empty, its controls failed or no law file was on disk; each
    way out now has its line.
- **What to do after a `check` now stands where an agent reads the run** (K346). The same field study saw one agent
  read result.json with its own code dozens of times and the console only through `tail`, the other read REPORT.md
  through grep. The advice of a run stood on the console alone: result.json kept the counts, the default profile printed
  the filing counts without a reason, and on a real petition a long list stood between the advisories and the end of the
  output. Now result.json opens with `advice` - every advisory line the console printed, word for word, each with its
  key and level - and its `decision` carries `do` beside each profile's counts: what to do about each reason it counts.
  One table (`decision.DO`) holds those sentences for every surface: the console's last lines (a «what to do» block
  after the decision, one line per reason, then one line naming the advisories above), result.json and REPORT.md's
  «Decision»; REPORT.md gains «What to do» with the advisory lines right below it. The console's first line says where
  the decision and the advice stand - Claude Code shows an output past ~30 000 characters only by its first 2 000. Rule 6
  of the rules for an AI assistant says where what to do stands now. Counts, verdicts and exit codes do not change.
- **krokai's rules for an AI assistant now stand where an agent meets them** (K317). A field study followed two real
  agents checking two petitions with krokai: neither reached the working discipline - one read only the first screen
  of `krokai agents`, the other never opened it, and neither matter block was in a folder their harness loads - and
  each then did what the discipline forbids. Short numbered rules (tiers, one library, open lines, exhibits, pictures,
  counts, which install runs) now have one home in the package and are printed first by `krokai agents` (AGENTS.md
  opens with them, inside the first 2 000 characters - the preview Claude Code shows of a long output), at the end of
  `krokai --help`, by every `krokai init` whatever its flags - with a line to copy them into the CLAUDE.md /
  AGENTS.md of the folder the session starts in, the file a compaction does not erase - and at the top of the matter
  block. `init`'s step 2 no longer sends drafts to `research/`. INSTALL-FOR-AI.md carries the version rule and says
  where the block is and is not read. A matter made earlier: `krokai init . --claude-md-only` refreshes its block.
- **`close`'s last line says what a clean result covers** (K332, K241). It was a bare «ALL CLEAR», which a non-lawyer
  reads as «ready to file». It now reads «ALL CLEAR for krokai's checks (filing profile): 12 quotation(s) in 2 filed
  document(s) hold against the sources on disk and the exhibits they cite. Not checked: the argument, statements
  without quotation marks, the forms and the package - that is a lawyer's review.» (the default profile names itself
  and points to `close --filing`). With no quotation of a filed document checked there is no ALL CLEAR: the default
  profile still exits 0 there, with a 🟡 line that says nothing was checked. Exit codes of the default profile are
  unchanged. A script that matched the whole line «ALL CLEAR» matches its start now.

### Fixed
- **A quotation that opens a new sentence is no longer cut by the previous sentence's «not» when that sentence ends
  with a footnote digit or a closing quotation mark** (K369). `check` decides that a quotation starts a sentence when a
  stop stands right before it, and splits sentences only right after a stop - so «… has not met this criterion.5 The
  Director found …» (a decision's footnote digit glued to its period) and «… wrote "the evidence does not meet this
  criterion." The Director did …» read TRUNCATED_OPENING, the negation taken from the sentence before. A closing mark
  after the stop (with or without a footnote digit) now ends the sentence before a capital; a glued digit does only
  after a lowercase word of three letters or more. Measured on law text first, by eye: a dotted abbreviation with a
  number glued to it («the H.R.1 Form … fee», the «not» before it governing the words after) is no sentence end, so
  «H.R.1», «U.S.5», «n.5» (a footnote cited inside a citation), «No.5», «so.5» and a digit before the stop («§ 204.5»)
  keep reading the negation, as before. `suite_k369_sentence_end_marks`.
- **A quotation found in the law is no longer bound to the citation of the unit next door** (K362). `check` takes a
  found quotation's address from the citations within 140 characters of it, and that ring also reaches the heading of
  the NEXT section («## 2. 8 CFR …» right under the words of the section before it) and the citation that closes the
  previous paragraph («… in the field." (8 CFR 996.1).» right before a quotation that opens its own paragraph).
  Measured on a real EB-1A audit and its research notes, every «found verbatim … but the address printed beside it
  points at …» such a citation produced was false: the drafter had named the source in words, in the section's own
  heading, or not at all. When the whole ring does not hold the words, the quotation is now asked once more of its own
  unit's citations - those two left out. A row the ring answers MATCHED is never asked again, so no right answer is
  lost; a heading ABOVE the words, a lead-in paragraph with its colon before or after the citation («…reads:», «…
  provides: (8 CFR …)») and a citation on the next plain line still address it, and a quotation whose own citation lacks the words still reads FOUND_ELSEWHERE. Not changed, measured: the next
  SENTENCE's citation on the same line - legal writing puts a quotation's source in the citation sentence after it and
  research notes put it in the next table cell, so every rule that dropped it lost dozens of right answers.
- **A quotation stopped before a second, parallel negative is no longer called a cut** (K361b). `check` read
  TRUNCATED_CONDITION when the source went on «, nor did the petitioner establish …» or «, nor does it require …»:
  `LIMITER_RE` opens a tail with «nor», yet such a clause is a second negative that leaves the quoted one true - every
  row of this shape read on real runs was a separate statement. The word alone is not safe: in statutes and regulations
  «nor» also closes a range («not less than … nor more than …»), adds a numeric cap that follows the clause, a proviso
  or a second exclusion of a definition. So a tail is cleared only when «nor» is followed by an auxiliary («nor
  shall», «nor does», «nor has» …), the sentence ends inside the 260 characters krokai reads after the quotation, and
  no other limiter word stands before that end. Graded before it shipped on law text it was not drawn from (AAO
  decisions, statutes, regulations, Federal Register rules): no real cut among the cleared places read, and every real
  cut of the sample it was drawn from stays red. Every door that asks the question inherits it - an exact match, a full
  stop added, a punctuation drift, the cited file asked alone, an ellipsis at the end (ELLIPSIS_HIDES there becomes a
  clean verdict); an ellipsis inside a quotation is still read by the gap test, which keeps «nor». A row whose cut flag
  hid an address mismatch now shows that mismatch (FOUND_ELSEWHERE). The mutation bank cuts where the checker itself
  reads a limiter in the source, so a cut before a parallel negative is no longer counted as a hole.
- **A decision kept under EOIR's own file name is known by its citation** (K359, K043e). `check` knew a decision's
  file by its name («V-I-N-Dec-P.pdf»), a «Cite as V I&N Dec. P» running head or a «Matter of X» caption in its
  first 120 characters. EOIR's PDFs of volumes 8-22 print no «Cite as», and `fetch` keeps a decision under EOIR's own
  file name («NNNN.pdf», «dl.pdf»): of 29 decisions `fetch` downloaded, 16 were unknown to their I&N citation and 11
  to their «Matter of X» - a footnote or a headnote before the caption, «In re X», a given name before the surname, a
  copy's provenance line. The drafter read «not in your sources ... Download it» about a file on disk, and a quotation
  from it was not checked there. Now a file IS the decision when its first «Interim Decision #N» - the number EOIR
  prints at the top of every page - starts in its first 600 characters with no «Matter of» / «In re» just before it,
  EOIR's list names one decision for N, and a caption after it names that decision's party. A citation's «Interim
  Decision #N», a later page's number, a list of decisions, an ID EOIR gives two decisions or a caption naming
  another party binds nothing; a page 1 without the running head still needs the rename `fetch` prints. A quotation
  beside such a citation is now compared with the decision itself: one the decision does not hold reads NOT_FOUND or
  FOUND_ELSEWHERE where it read «not in your sources» - including, where a line quotes two sources, a quotation whose
  own citation is not the one beside it. EOIR's list as data (the index, the names, a decision's own number) moved
  from `eoir` to a new module, `eoir_index`, a layer down, so the citation rules can read it; `eoir` re-exports every
  name.
- **A quotation is read at every place a file quotes it** (K278). Since K277 a quotation was read at the first
  place the file quoted it, one site per file: whatever the drafter printed beside its second place - another
  citation, a pincite, an exhibit id - went unchecked, and a letter kept as sections read a quotation repeated
  across them at more places than the same letter assembled. Each quoted place is now a site of its own: its
  citation joins the address (a quotation cited only at its second place is no longer «no citation near»), its
  pincite is compared with the printed page, its exhibit is asked, and the subsection advisory reads the
  citation attached at that place. `sites[]` in result.json is one entry per quoted PLACE now, with `line` (the
  line it stands on, in the text krokai read) and `at`; the K342b own-line references are `line_refs` /
  `line_refs_near`. REPORT.md «Used in» counts files, not places, and names the lines of each place; a pincite
  is named at `file:line`. An address, a kind of miss or a pincite verdict can move on a draft that quotes the
  same words twice.
- **Three law-side flags stop reading the wrong place** (K342b). Traced on a real EB-1A audit, most of krokai's
  «cut before a negation», «cut before its limiter» and «found elsewhere» rows were not about the quotation at all:
  - «including, but not limited to:» opens a list - `TRUNCATED_OPENING` read its «not» as a negation. The idiom's
    words («not (necessarily) limited to») no longer count; a real negation inside the same six words still does.
  - A FOUND quotation's address was pooled over every place it stands, every tier: a research note quoting the same
    words under its own citation, or the next line's citation, became the filed text's address and read
    `FOUND_ELSEWHERE`. Now tier C's places address a quotation only when no tier A / B place carries it, and a place
    whose own line carries a legal reference inside the near ring takes its citations from that line. A line that
    cites nothing keeps the whole near ring (K179b's reason), so a citation standing under the words still binds them.
  - A quotation no citation binds was `TRUNCATED_*` as soon as ONE of the places its words stand cut them - a phrase
    found in many decisions read «cut» because a few use it in a negative finding. Now the file its own line cites
    decides when it holds the words; else the quotation is cut when at least half of its places cut it, and a cleared
    row reads `VERIFIED` with the count in its detail («of the 9 places krokai read the words at, 2 cut them» - krokai
    reads up to 40 places, so a phrase standing in hundreds of files says 40). A quotation its
    citation binds is judged at that file, as before.
- **A quotation of 45-59 characters is looked for at its cited address before krokai says it is not there** (K340).
  `check` takes quotations from 45 characters, but the repair that re-tests a quotation inside the file its citation
  names started at 60. In between, a correct and correctly cited quotation that the global search met first in
  another document - a decision quoting the Policy Manual - read `FOUND_ELSEWHERE`, «and the string is NOT there»,
  while the cited chapter held it word for word: an absence no search had made, on a real petition's short Policy
  Manual phrases. The 60-character floor guarded against a stock phrase standing in the cited file by coincidence,
  but a stock phrase is not a matter of length: longer quotations the repair finds stand in many files too, and the
  global search already calls a 45-character quotation verified wherever it stands. The repair (and its elided twin)
  now searches every quotation `check` takes, with the same tiers; a short quotation the cited file does not hold
  still reads `FOUND_ELSEWHERE`, now after a search. Quotations of 60 characters or more are unchanged.
- **A CFR section ends where its effective-date note reprints it** (K314). The CFR annual edition prints, after a
  section amended with a later effective date, «EFFECTIVE DATE NOTE: ... the revised text is set forth as follows: §
  274a.2 Verification of identity and employment authorization (b) * * * (1) * * * (vii) ...» - the amended paragraphs,
  reprinted. krokai ended the section at that reprint only when it read the reprint as a heading; when the reprinted
  title had no period, or its period was followed by «* * *» or by a paragraph other than (a), the section ran on over
  the note to the next section, and the note's paragraphs were read inside the section's own. On govinfo's 2025 volume of title 8 (PDF and XML) five
  sections ran on - 208.30, 208.33, 274a.2, 1003.42, 1208.30 - and an invented 8 CFR 274a.2(i)(1) or 1003.42(i)(1)
  read «exists», as did 1003.42(d)(1), whose (d) has no (1) in that edition (the (1) belongs to a 2020 amendment whose
  effective date was delayed again and again). Now a note's reprint ends the section it follows, and a reprint read as a
  heading is never the section's text, even when it is longer. eCFR's own notes reprint nothing and change nothing; a
  section a note ADDS keeps its heading. A copy's text is its text as of its edition: words amended in after it (274a.2's
  new sentence, effective January 13, 2025 by its note, which eCFR prints in the paragraph) are read in a current copy,
  not in the older edition's note.
- **A Federal Register citation binds the document itself, not the files that cite it** (K305 + K321; found on an AI
  agent's matter). «91 FR 22952» is the document that begins on page 22952 of volume 91, and a pincite is any page
  inside it - but krokai bound such a citation only by a file NAME holding it or by a text that PRINTS it, and the
  second is every later rule that cites the document and every eCFR source note. A document saved under its FR Doc
  number (as govinfo and federalregister.gov name it) bound nothing: a quotation of an April rule read FOUND_ELSEWHERE
  because its citation bound a May rule that cites it, and a quotation of the rule's own words read «not in your
  sources folder» while the rule was there. The pack's `[[Page N]]` test never fired (the corpus strips the markers
  before indexing). Now the document names itself - GPO's text header «[Federal Register Volume 91, Number 82 (...)]
  [Pages 22952-22973]», or the running heads of a PDF's pages (also the head of a page that opens a section) - and is
  the citation's home whenever it is on disk; a page two documents share (one ends on it, the next begins) binds both,
  and the same page number in another volume binds neither. A file that only prints the citation is a home only when
  no such document is on disk, as for a CFR part since K228b - so words that stand only in a later rule citing it read
  FOUND_ELSEWHERE «a file that only CITES 91 FR 22952» instead of MATCHED.
- **The exhibit advisory counts apart a quotation the exhibit beside it does not own, and never asks a file in
  another script** (K341; found on an AI agent's audit of a filed petition). `check` asks a NOT FOUND quotation of the
  exhibit attached to it (K183) - but the audit labelled each quotation with its own source («[LABEL: "…"]», «LABEL
  ("…")»: a line of the petition, a practice page, a file path) while the line or the table named an exhibit for
  another quotation; a table row took another row's exhibit; the audit quoted the petition's own words; and Russian
  words were asked of an English translation. Most of its «not in its text» lines were not that exhibit's quotations.
  Now every attached exhibit is still asked - no clean answer is lost - but an answer other than «the words stand
  there» is counted apart, «not its own quotation», with its reason, when the quotation's own label names a source
  and not this exhibit (a reference krokai reads, or a token mixing a letter and a digit, a path, a URL - a label of
  words never counts; a label naming the exhibit in any spelling, «Z4_EN», confirms it), when a table row or list
  item takes the exhibit from another row or item (a lead-in ending in «:» above it and the item it is nested under
  still count), or when a note outside tier A quotes words that stand in a tier A draft. A file holding fewer letters
  of the quotation's script than the quotation is «another script», not compared, and the id's original with no text
  layer is named. Under `--filing` such a row reads NOT CHECKED, never «to fix». The kind of a miss, the verdict and
  the address do not move: on two real petitions not one answer changed.
- **An exhibit id joined by a hyphen or an underscore is read - in file names and in text; an original beside its
  translation is no DUPLICATE; a package whose files carry no id says so first** (K324 + K296; found on two real
  packages built by AI agents). One named every exhibit file «Exhibit-A1-<name>.pdf» (its translation «…_EN (1).pdf»)
  in folders «Exhibit A» … «Exhibit-R»: krokai wanted a space after the word, read no id from any file, and
  `check-exhibits` opened with a «cited, no file» line for every exhibit the petition cites - the cause far
  below. A file name that opens with the word Exhibit joined to an id by a space, a hyphen or an underscore now
  names that id, of any series (the word decides, as in a text); a folder «Exhibit-R» declares series R as «Exhibit R»
  does; the plural joined to an id («EXHIBITS_R12.md» - an agent's list at revision 12) stays no exhibit. In text,
  «Exhibit G5-Letter from the employer» - a title word joined to the id by a dash - cites G-5: after a dashless id, a
  word of two or more letters ends the id at the dash, in any case or script; a range («T1-T9», «T3-Exhibit T9») and
  a lone letter («H1-B», «C7-A») keep the rule they had. The DUPLICATE section counts a file whose name carries a
  translation marker after the id («EN», «ENG», «English», «translation», «перевод») apart from the originals: a
  foreign-language document is filed with its English translation (8 CFR 103.2(b)(3)), so «Exhibit T12.pdf» + «Exhibit
  T12 EN.pdf» is one exhibit, named on a line of its own; two originals or two translations without part suffixes are
  still a DUPLICATE. And when as many exhibit files carry no id krokai reads as carry one, `check-exhibits` opens with
  «EXHIBIT FILES WITHOUT AN ID KROKAI READS - N of M» and what to do - name COPIES of the files the way the petition
  cites them, from the agent's own file -> exhibit map if it made one; krokai reads ids from file names, never from a
  table (`exhibit_check.reconcile` returns «blind» and «translations»).
- **A row that introduces an exhibit inside the argument cites it, and its final-list twin states no second figure**
  (K350; found on a real EB-2 NIW petition). A petition drafted the way AI assistants draft them introduces each
  exhibit right after the paragraph that relies on it - «**Exhibit 12** – title», often after a «Link: https://…»
  line - and repeats every row in a final list. `check-exhibits` read all those rows as the list, so «LISTED, NEVER
  CITED IN A SENTENCE» named the very exhibits the argument introduces, and EXHIBIT FIGURES held a final-list row's
  date to its exhibit a second time. A run of rows whose nearest line before it - past blank lines, row-like lines,
  tables and «…:» lead-ins - is argument prose (over 120 characters, a sentence's end or a web address) introduces
  its exhibits: they count as cited AND stay listed, so «cited, not listed» and «file not listed» read as before. A
  heading, any other short line, the document's start and the document's main list (the most ids, at least half of
  them, three rows or more) keep a list: a cover letter's index tables and its second, sectioned list - plain short
  headings in a .docx - keep every true «never cited». The EXHIBIT LIST section says how many rows it read as
  introductions (result.json «introductions»). In EXHIBIT FIGURES a row of the document's own list drops each figure
  another sentence of the same document states for that exhibit, in any shape (counted once; REPORT.md says how
  many); a figure only the list row states is still compared. Measured before the build on four real populations
  (an NIW petition, an I-140 letter as .md and .docx, filed I-485 briefs, an EB-1A petition): no true finding lost.
  Still read as a list: rows under a criterion heading inside the argument. Read wrong: a list section outside the
  main list whose own heading ends a sentence («A. Identity documents.») - it introduces.
- **A petition that NUMBERS its exhibits is read like a lettered one** (K347 + K349; found on a real EB-2 NIW
  petition). «Exhibit 12», «(Exhibit 31, 38)», «Exhibits 61-64», «Exhibits 8 through 10», «Exh. 7», «Exhibit No. 5»,
  «Exhibit 3B» (a sub-exhibit) and «Exhibit 2.1» are exhibit ids now; the id grammar demanded a series letter, so a
  numbered package had no exhibit krokai saw - no file matched, no missing exhibit was named, its list read «none
  found» and every exhibit advisory compared nothing, short of rewriting the filed text. A number counts only after
  the capital word (Exhibit / Exh. / Ex. - a lower-case «exhibit 30%» is a verb) or in the list that word opened, 1-3
  digits (no year, no date), and a file named «Exhibit 12 - …» (any case, «exhibit_12.pdf», «Ex 12 …») carries it - a
  file named with a bare number («01-memo.md») never does, and `check-exhibits` says how to name it. A «No.» or «#»
  column's row numbers are no exhibits; a list stops at «;» and at a number a word follows («Exhibit 5 and 6 months»).
  Lettered packages read as before, except a number written where a series letter belongs («Exhibit Q12-1, Exhibit
  12-2»): `check-exhibits` names it with the lettered file beside it. `--exhibit 12` names a numbered exhibit.
- **«Form G-1650» is a form, not an exhibit with no file** (K349). USCIS's fee-payment forms G-1650 (ACH) and G-1651
  (paper fee exemption) joined G-1450 in the code list (uscis.gov «Filing Fees», read 2026-12-13), and a bare id right
  after the word «Form» / «Forms» is never an exhibit - under `check --filing` it was a false «not checked».
- **A picture placed as an exhibit is no longer read as text** (K280 + K348; found by a probe, then on a real
  petition's exhibits). `read_any`'s plain-text reader decoded a phone photo's bytes - a .jpg or .png exhibit came back
  as thousands of characters of noise, and the exhibit advisories compared quotations and figures with it: an evidence
  quotation read «NOT in its text» of a .jpg, a figure «not in» a photo, and under the filing profile that «NOT in its
  text» counted as «to fix». The NUL-byte guard never ran there (it guards the drafts `check` examines; a saved web page
  can hold a stray NUL, so a NUL proves nothing). One rule now, `readers.text_kind`: an image file (.jpg, .png, .heic
  ...) or another format that is not text (.xlsx, .numbers, .rtf ...), by its name or by its own first bytes, is never
  decoded - `read_any` gives no text, a corpus lists it unread with the reason, and every reader of exhibit files
  (quotations, figures, stages, shared letters) splits it off before reading. An exhibit made of pictures says «an
  image file - read it by eye, or put it into a PDF with an OCR text layer»; a quotation a picture touches (an exhibit
  that is only an image, or a text file lacking the words beside an image of the same id) is NOT CHECKED under filing
  as a picture question - «read the image itself» - never «to fix», unless a text file of the exhibit holds the words
  clean. The exhibit walker now takes a .heic photo, a .numbers / .pages / .key file and their kin: such files read
  «no file named with the id» before. A text exhibit answers as before.
- **Under the filing profile, nothing checked is no longer a pass** (K332; an outside audit's first finding,
  re-measured on invented matters). `check --filing` exited 0 and `close --filing` printed ALL CLEAR on an empty
  EB-2 NIW or O-1A petition workspace, on three EB-1A sections declared and never written, on a letter kept only in
  `research/` (tier C), on a filed letter in PDF - damaged, valid with an invented quotation, or scanned - on a letter
  citing an exhibit no file holds, and after `check --strict-address` had exited 5. Now, under filing: no quotation in
  a tier A document (krokai's own bank, queue and register aside) and an exhibit cited with no file are NOT CHECKED
  (exit 4); a document of tiers A+B in a format `check` does not read is NOT READ (exit 3) unless a .docx / .md / .txt
  of the same name stands beside it; `close --filing` gates a workspace with no section and every red item of
  `petition status` - which now names a section that declares a criterion and holds no text; `--strict-address` is
  written into the report and the record before they are kept, and `close` reads it (gated under filing, 🟡
  otherwise); `close --filing` with no check recorded is red. Every surface shows the same decision; the default
  profile's codes are unchanged (a .pdf beside the drafts is still named, never gated, there).
- **`krokai labels`: what the K330b review found, each reproduced on an invented PDF first** (K330c). `labels add`
  set a label under an annotation (a white one hid half of it; a print-only one shows on paper alone), across a light
  rule the pixel test read as paper, and black on a dark page; it labelled an owner-password file (it opens without
  asking, and the copy kept the encryption USCIS asks to leave out), a digitally signed file (readers then report it
  changed since signing) and a file whose layer hidden by default held words under the label; and it replaced another
  tool's /PieceInfo entry. Now those spots are not free, those files are refused with the reason, and the entry is
  kept. `verify` now names a revision appended after krokai's and any catalog entry the revision changed (MuPDF's
  writer turns /PageMode to /UseAttachments in a file with attachments), and re-proves the label's spot on the
  original page. `labels audit` reads a krokai-labelled copy's original too (a band-damaged original read ✅), calls a
  hidden «Page 1 of 5» a page number, and one file the PDF engine fails on no longer ends a batch.
- **A lettered part cited in upper case is read against its copy** (K254). A CFR part with a letter - 274a, 245a,
  213a - prints its headings in lower case in every copy (eCFR, govinfo's PDF and XML, LII: no upper-case heading in
  491 files on disk), but the law's own texts write it both ways: eCFR's text of part 274a says «pursuant to
  274A.12(c)», a final rule «under 8 CFR 274A.12(c)(10)», govinfo's volume «8 CFR 210.2 and 245A.2». krokai looked
  the cited section up in the draft's case, so a citation written «274A.12» read «not checked - the cited section's
  own text is not in your corpus» beside the part's copy, and an invented paragraph under it passed in silence; `check
  --ecfr` read «no copy» for a section whose first spelling in the drafts was upper case. The short form of an INA
  section written in the Act's own upper case («Section 245A(b)» after «INA § 245A(a)») was «not resolved» - never
  read - the same way. Both lookups are in the copies' case now; every line keeps the draft's spelling. Measured on a
  matter built from real copies (eCFR's parts 274a, 245a and 245, govinfo's 2025 title 8 volume, uscode.house.gov):
  4 of 14 citations read «exists» before, 9 after, and two invented paths are named that were not. On 1 003
  files on disk (law copies, final rules, decisions, a petition matter, the two built matters) the citations that moved are the short forms
  of INA sections with a letter, now read, and three final rules' «8 CFR 274A.12»; no section's text moved.
- **A CFR copy saved from govinfo's annual-edition PDF reads its sections whole** (K306). Every page of the annual
  edition prints a running head - the page number, «8 CFR Ch. I (1-1-25 Edition)» or the chapter's agency, and the
  section number «§ 214.2» - and krokai took such a head for the section's own heading wherever the page's text opens
  with a capital. Of two headings of one section krokai keeps the longer stretch, so on govinfo's PDF of
  8 CFR 214.2 the section shrank to the text between two page heads and 34 real O-1 paths - all of paragraph (o) -
  read «the cited section does not print this subsection»; an odd page's head, which names the LAST section on the
  page, also cut the section before it. A running head is no heading now: the text before it ends in the edition's
  even-page head or in a page number and the chapter's agency, two to ten words of letters. Measured on 20 govinfo
  PDFs - the whole 2025 volume of title 8, parts, single sections, the 2012 to 2025 editions, titles 20 and 22: 107 of
  1 117 sections started at a page head or were cut by one, now none; on 1 737 other copies on disk (eCFR, LII,
  govinfo's XML, publishers' pages) no section moved. A section still ends where its effective-date note prints its
  heading again, as before.
- **A paragraph that does not exist no longer reads present from the last item of a list** (K304). A list's last
  item - a tenth item «(x)» with no «(xi)», a fifth «(v)» with no «(vi)», a one-item list's «(i)», a statute's last
  subclause «(V)» - has no later numeral to show that it is a list item, and it read as the letter of the top level:
  an invented 8 CFR 214.2(x) read present from the last item of a list in 214.2(q), and so did about forty other
  invented paragraphs - 8 CFR 204.5(x) and 8 U.S.C. 1153(b)(5)(V) among them - where `check` should say «the cited
  section does not print this subsection». Now what follows such an item decides: the next letter («(y)» after
  «(x)») keeps it a letter; a list item's own first child («(A)»; in the U.S. Code «(I)» or «(aa)»), or a marker
  that continues a list open since the letter before it («(3)» after a «(2)», the letter «(r)» after a «(q)»), makes
  it a list item. Measured on 192 CFR and U.S. Code sections downloaded from their publishers: no real paragraph
  lost - the real 8 CFR 245a.2(v), after a list in (u) that ends at (iv), and the V visa paragraph
  8 U.S.C. 1101(a)(15)(V), which an earlier version of this test read as list items, stay letters.
- **On eCFR's own copy - the one krokai downloads by default - the last paragraph of a list reads to its true end**
  (K307). When a paragraph is the last of its list, krokai looks for the next sibling in any print form (0.32.0, for
  an italic list's last item read at a shallow level). For a plain paragraph that second search took the first italic
  «( n+1 )» of a deeper list INSIDE the paragraph: 8 CFR 214.2(f)(10)(ii) (optional practical training) ended inside
  its own (C), so (f)(10)(ii)(D) and (E) read «the cited section does not print this subsection»; so did
  212.19(c)(2)(ii)(B)(3) and (c)(2)(iii), and the affidavit of support's income rules 213a.2(c)(2)(i)(C)(3)-(5),
  (c)(2)(i)(D) and (c)(2)(iii)-(vi). The second search now skips an «( n+1 )» that continues a deeper list of its own
  print form. Measured on every CFR section on disk: no path lost, those paths read with their true ends - the same
  ends a copy without the italics has read since K276b - and an italic list's last item read at a shallow level still
  ends at the plain paragraph after it.
- **A CFR copy without eCFR's italics - a govinfo PDF, LII's page, a text export - reads its deep paragraphs again**
  (K276b). eCFR prints a CFR path's fifth level in italics, «( 4 )»; a PDF, LII and a text copy print it «(4)», like
  the second level, so on such a copy 8 CFR 214.2(o)(3) ended at its own criterion (o)(3)(iii)(B)(4), and 25 real O-1
  criteria - (o)(3)(iii)(B)(4)-(8), (iii)(C), (iv), (v) and their items - read «the cited section does not print this
  subsection». On every CFR section on disk, flattened, 59 of 5 426 paragraph ends moved to a deeper marker. A
  paragraph now skips an «(n+1)» that continues a deeper list ending at another «(n)» - a list that starts right after
  an upper letter (a roman list: after such a list's digit) and that no outer marker has closed before it. Measured
  after the change: 4 of the 59 left (an eCFR typo «(vi)» for «(iv)» in 274a.2, eCFR's own plain «(1)» beside an
  italic «( 2 )», and a list's last item whose letter-or-numeral question is still open), none of the 5 426 read past
  its own end, and an eCFR copy reads as before - except 8 CFR 245.1, which eCFR prints with no italics at all and where
  (e)(3)(v)(A)(4)-(7), (B), (vi) and (vii) were missing too.
- **A letter paragraph that is also a roman numeral - (i) after (h), a capital (I) after (H) - is read where it
  stands** (K275). The subsection check (`check`'s cited-subsection lines, `library --category`, the petition
  workspace) decides whether a cited CFR or U.S.C. paragraph exists and where its words are. Where the letter (i)
  holds a list of its own, the walker took that list's (ii) as proof that the (i) itself was a list item: in
  8 CFR 204.5, the EB-1 section, the reading of (h) «Aliens with extraordinary ability» ran on past (i)
  «Outstanding professors and researchers» to the end of the section, and 204.5(i)(2) was read at (g)(2) - a
  quotation could be judged against the wrong paragraph, and an invented 204.5(h)(3)(xi) read absent only by luck.
  Measured on every CFR and U.S.C. copy on disk: the same shape in 8 CFR 204.2, 212.2, 214.15, 214.211, 245.24,
  8 U.S.C. 1184(i) (the specialty occupation definition), 1255(i) and the capital (I) of 1101(a)(27), 1153(b)(5)
  and 1154(a)(1); and in most sections with a letter (i), a list item (i) earlier in the section was the letter's
  first reading. Now lists are matched like brackets - a (ii) proves an (i) a list item only when it closes THAT
  (i) before the next letter; a list item (i) is no reading of the letter (i); and an italic «( i )» (eCFR prints
  only the fifth and sixth levels in italics) is never a letter where the section prints its letters plain. A
  list's last item, which has no successor, is the K304 entry above.
- **A quotation found only in a document that CITES the rule no longer reads MATCHED under the rule's citation**
  (K228b). `check` binds a CFR part (a U.S. Code section) to any file that cites its sections often enough - so a
  decision, a Federal Register rule or a manual chapter that cites the part counted as the part's home, and a
  sentence only that document writes, quoted under the rule's citation, read clean and MATCHED: measured with
  8 CFR 204.5 and Matter of Dhanasar on disk (the same row read NOT_FOUND with the regulation alone), and on 40 of 40
  such quotations sampled from a shelf of 437 law files - nothing else in the report named them. Now, when a file
  that IS the rule is on disk (its file name names it, or it prints the rule's own section heading in its first
  8 000 characters - a download named after its host, an agency page reprinting the regulation), a quotation found in
  a file that only cites the rule reads FOUND_ELSEWHERE, and the detail names that file as one that only cites the
  rule. It stays MATCHED when the rule's own file holds the words too (asked with the same comparison, so a short
  fragment, an elided or an altered quotation keeps its verdict), or when a citation in the wider ±400-character ring
  names the document the words stand in - a petition that quotes a Federal Register preamble under that document's
  heading, with the next heading's CFR citation closest to the quotation. The old words of an amended rule, found
  first in a Federal Register rule that quotes them, read SUPERSEDED_EDITION when the older edition is on disk -
  never clean. With no file of the rule on disk, a file that cites it stays its home, as before. On six filed papers
  no verdict moved; on the shelf, 33 of the 40 sampled quotations now read FOUND_ELSEWHERE.

### Upgrading from 0.32.0

Measured on Windows on throwaway installs of 0.32.0 from PyPI, each with a matter 0.32.0 made, with pipx 1.21.5 and
uv 0.13.16:

- Installed with pip: run `python -m krokai upgrade` (or `pip install -U krokai`) from inside the matter - run there,
  it also refreshes the matter's assistant block and installs the exhibit-labels skill. `krokai upgrade` run through
  the install's `krokai.exe` stops before pip, changes nothing and prints that command.
- Installed with pipx: run `pipx upgrade krokai`, then `krokai init . --claude-md-only` in each matter. 0.32.0's own
  `krokai upgrade` runs pipx from inside the `krokai.exe` it was started from, which Windows will not let pipx move:
  it ends in pipx's own traceback (`PermissionError`, WinError 32), and the install reads 0.33.0 afterwards all the same.
- Installed as a uv tool: `uv tool upgrade krokai`, then `krokai init . --claude-md-only` in each matter. 0.32.0's own
  `krokai upgrade` takes 0.33.0 too, prints «Failed to install entrypoint» and refreshes the matter it ran in; a later
  `uv tool upgrade krokai` says «Nothing to upgrade». A uv install pinned to a version stays on it; `uv tool install
  krokai@latest` takes the new release.
- 🔴 The assistant block 0.32.0 wrote into a matter's CLAUDE.md is not the one 0.33.0 writes (it now opens with the
  seven rules). A package manager's own upgrade leaves it and adds no skill - measured after `pipx upgrade krokai`;
  `krokai doctor` names a block that differs, and `krokai init . --claude-md-only` re-renders it.
- Exit codes that changed: `petition status` exits 1 while a red item stands (it was 0); `check --filing` exits 4 when
  tier A holds no quotation (it was 0). A script that reads them reads the new values.
- A petition workspace 0.32.0 made keeps «decision_profile» «compat»; `petition init` run again says how to switch.
  The first `petition init` in a matter with no workspace sets «filing», and `check` and `close` then exit non-zero
  while something blocks filing.
- A matter 0.32.0 made has no exhibits/ layers; `krokai evidence add` records a file in its exhibits/ as it stands.
- An installed 0.32.0 states this release by itself once it has been 24 hours on PyPI (one check a day at most; off
  with `KROKAI_UPDATE_CHECK=0`).

## [0.32.0] - 2026-12-11

Take this update if you draft petitions with an AI: 0.31.0 checks the quotations of a draft; 0.32.0 also
reads what the draft says about its exhibits, and decides in one place what blocks a filing. What changes
for you, in short:

- `check --filing` and `close --filing` give ONE decision of what blocks a filing as the exit code (or
  «decision_profile» in casefile.json), and the run names the build that graded it.
- A petition letter can be kept as section files, each declaring the criteria it argues: `krokai petition
  init`, `choose`, `confirm`, `status`, `split`, `assemble`; the categories ship as data (`library
  --category`), and `agents --petition <category> --criterion <id>` prints the research protocol for one
  criterion.
- AAO non-precedent decisions are a citation kind: `fetch-aao` downloads one by its file id and keeps it
  only when its own page 1 proves it, `aao find` points to decisions by criterion offline, and `check
  --aao` asks uscis.gov whether each cited one is at its address (network, opt-in).
- The dates the assistant drafts from: `krokai dates` and `krokai research`; `check --ecfr` and `check
  --pm-history` (network, opt-in) list what changed in a cited regulation or Policy Manual chapter after
  the date of your copy - a listing, never a verdict or the exit code.
- `check` reads the exhibits a sentence cites: a figure it states is held to the one exhibit it cites, an
  act its exhibits show only as the stage before it is named, support letters that share long runs of the
  same words are named, and the two sides of a salary comparison are set side by side.
- `facts import <table>` takes an outside extractor's table of facts and banks a row only through krokai's
  own slice of the exhibit.
- The subsection a citation names is read against the cited section on disk; every command that reads the
  corpus starts faster; a new matter loads every citation pack that ships.
- The PDF, Word and download extras require versions with no known advisory.

How to take it: «Upgrading from 0.31.0» at the end of this section.

### Added
- **`facts import <table>` - an outside extractor's table of facts, banked only through krokai's own slice**
  (K119b). A notebook tool's report exported to a sheet, a chat model's table or a JSON list - a fact, the words
  quoted for it, the file, the page - reached the fact bank only through a hand-typed `facts add` per row. Measured
  on a real export of 19 synthetic exhibits: ONE sheet whose headers were the user's own request words; 26 of 28
  quotations verbatim on the cited page, 2 quoting a scan krokai cannot read; a second extractor read a page image
  right where the OCR copy was wrong. What no row-by-row «found» shows: a year an OCR engine misread, kept with
  confidence; a value merged in from the next sentence; a conflicting date no row quotes. Now each row's source cell
  names its exhibit (the file name, else an id), the quotation is asked of that exhibit's own files, and only words
  held clean are sliced by `bank add`'s slicer from the exhibit's own text, between anchors that never overlap.
  One line per row - located on the cited page or another, the words differ, in another exhibit, not found, in
  pieces, not compared (no file, no text layer, a picture page) - with the fact's own values its slice lacks and
  the OCR label or caveat; then what no row shows: exhibits no row cites and dated sentences no imported row
  covers. Dry run by default; `--apply` writes only the rows krokai sliced, re-reads each and never writes one
  twice; the row's words and its fact never enter the bank. Reads CSV / TSV (UTF-8), .xlsx (standard library
  only), JSON and markdown tables; columns by their header words or `--quote-col` / `--source-col` /
  `--page-col` / `--fact-col`; `--exhibit` for a table with no source column; `--strict` exits 1 when a row was
  not imported.
- **`facts import` lists the UNDATED sentences no row covers that name the beneficiary, say he / she, speak in
  the first person or give an opinion** (K297, K297b). The omission list named only sentences carrying a date, an
  amount or a number - so a recommendation letter's opinion («In my opinion, Dr. X's method is among the most
  significant advances ...»), the sentence a drafter most often restates as fact, left no trace when an extraction
  skipped it: most runs of a ten-run extractor benchmark did. Listing every undated sentence drowns it - a long
  letter holds dozens. Views frozen before any grade, measured on a synthetic matter and on real exhibits: the ones
  naming the beneficiary or saying he / she showed every such miss at about one line per long exhibit; widened by
  first-person and opinion-marker sentences, the view still passed on a held-out real package and also holds the
  opinions about the person's work that name no one. The ones about the beneficiary come first - in document order
  a letter's introduction of its own writer pushed them past the fifth line. 5 lines per exhibit, `--all-omissions`
  lists all; never the exit code. The name comes from the new casefile.json field `"beneficiary"` (a string, or a
  list of spellings; a title, an initial or a degree in it matches nothing by itself); without it the undated
  sentences are counted, with the field to set. Both lists now cut sentences with the draft check's splitter: the
  first build cut after «Dr.», «U.S.», «Inc.», «e.g.» and printed an opinion apart from its holder.
- **ONE DECISION of what blocks a filing - `check --filing`, `close --filing`, `"decision_profile"`** (K226b). On
  six real filed papers `check --strict` exited 1 on every one, decided by EVIDENCE quotations - words of letters
  and articles a corpus of law was never going to hold - while the facts it kept out of its exit code held real
  defects (a headnote quoted under the opinion's pincite, a decision under the wrong tribunal, an unfilled
  placeholder). `krokai/decision.py` is now the one home of «which facts block»: the default profile, `compat`,
  gives `--strict` exactly the codes it always gave; the `filing` profile (opt-in: `check --filing`, or
  `"decision_profile": "filing"` in casefile.json) asks an evidence quotation of its OWN exhibit - held clean there
  it passes, flagged in the exhibit's text it needs a human (exit 1), with no answer or on a picture / OCR page it
  is NOT CHECKED (exit 4) - and adds a pincite to another page, words only in a headnote or a separate opinion, an
  EOIR mismatch, an unfilled placeholder and an open marker to what needs a human. Removed evidence never passes:
  an exhibit reference or file deleted reads NOT CHECKED, a pincite deleted from a bound citation reads «no pin»,
  NOT CHECKED. Every run prints the filing decision's line; REPORT.md opens with both profiles side by side;
  `close` [9] gates on the recorded filing decision under that profile (`close --filing`, the casefile, or a last
  check run with `--filing`), and names it under the default one. An address, a recital, a subsection's meaning,
  the exhibit heuristics, the network advisories and the reading aids stay out of both, each for its measured
  reason (`krokai/decision.py`). Run again on the same six papers (K226c), `compat` changed no exit code and no
  row, and `filing` passed the evidence quotations each paper's own exhibits hold and sent the defects above to
  a human.
- **The run names its BUILD** (K226b): result.json (`"decision"`, `"drafts"` with the sha256 of each draft as
  read), `.krokai/last_check.json` (now version 2) and REPORT.md's «Graded by» carry `git <describe>` from a clone,
  `installed <version>` from an installed package, or `unknown` - a clone of unreleased code used to say the
  version of the release before it. The default report folder is named to the second.
- **SALARY COMPARISONS in `check` - the two sides of a salary comparison, side by side** (K271b). An AI chat's
  research for the high-salary criterion compared one occupation with another's category, total pay with base
  salaries, and figures of different years - every number true and quoted right, so every check stayed green.
  `krokai facts add --side own|benchmark` now banks each side with what the drafter read in its exhibit: the
  occupation (`--soc` first), the measure (`--unit`, `--pay`), `--period` (`--prospective`), `--place`,
  `--currency`, and a benchmark's `--statistic` and `--source-kind`; each value is held to the slice, and a value
  the slice does not say is named. A sentence citing both sides («$X [F-001] ... $Y [F-002]», each marker right
  after its figure - one marker for both reads a swapped pair green, and is named) is set side by side in `check`
  (console, REPORT.md «Salary comparisons», result.json `salary_comparisons`) and in `petition status` for a
  salary criterion: each attribute that differs or is not stated is named, with the words for that kind from your
  bank or a ready `bank add` dry run of the Policy Manual's sentence. Titles are never judged by their words (the
  SOC code settles the occupation), a prospective salary is never named for being prospective, and nothing here is
  a verdict or reaches the exit code.
- **`krokai aao find <category> <criterion> ...` - AAO decisions by criterion, offline** (K270b). A drafter looking
  for AAO non-precedent decisions on one EB-1A criterion or NIW prong had an AI chat naming decisions from memory, or
  uscis.gov's listing, which has no criterion search. krokai now ships a compact index built from the public
  ImmigrationReason dataset (CC BY 4.0; Hugging Face `afsharrad/immigration-reason`, a pinned revision whose sha256
  stands in the index's header): per decision only its uscis.gov file id and the criteria the dataset's row NAMES -
  never the dataset's text, summaries, findings («met», «not met») or dates, which are a language model's reading.
  `find` prints the newest ids, each with its `krokai fetch-aao <ID>` line, and beside them what «names» means (a
  finding of any kind), uscis.gov's non-precedent label, the attribution and license, the authors' own statement
  that the dataset is not intended for guiding pending petitions, the coverage (the file ids end with 2026-03; no row
  is dated 2025-07 to 2026-01) and uscis.gov's own listing for later decisions. Measured before it was built: every
  id checked is a real decision at uscis.gov (423 of 423), and an EB-1A criterion a row names stands in the official
  text 57 times of 60. Several criteria list the decisions naming all of them; `--since` / `--until` take the file
  id's year (its name, not always the decision's date). EB-1B and O-1 are not in the dataset - the command says so and
  points to the listing. An index whose row count or data hash differ from its header is refused, never read as a
  shorter list. `agents --petition <category> --criterion <id>` names the command where the index holds the category.
- **Older AAO decisions and the newer page's OCR dates** (K042e, a fix of K042b's unreleased `fetch-aao` /
  `check --aao`). Measured on 34 decisions of 2005-2015, ~80 of 2019-2026 and the shelf's other official documents:
  - Two file names. uscis.gov names most 2006-2012 files with a Title-case month (``Jun312009_01B5203.pdf``, an
    invented id) on a case-sensitive path and every other year in capitals; krokai built the capitals name only, so
    27 of 29 measured 2006-2012 decisions were «not at the address». `fetch-aao` and `check --aao` now ask the
    likelier name first and the other after a 404; `check --aao` keeps the URL that answered, asks a one-name «not at
    the address» again, counts every request against the run's 20 and never records half an answer.
  - The older page 1 (2005 to spring 2015) prints no non-precedent title: «Administrative Appeals Office»,
    «PETITION:» (or «APPLICATION:») and the category stand there, and the date is a stamp the OCR layer reads well,
    badly («AUG 2 7 2014»), with another year or not at all. Such a page is kept when the stamp is the id's date;
    refused when a complete stamp prints another month or day; kept with a 🟡 line when the stamp prints only
    another year or nothing legible - the line says the date is not proven and that a same-folder decision filed
    under another name would pass too. Page 1 of each PDF engine is read beside the product's text.
  - The newer page: JULY read «WLY» by the OCR layer, «SEPT.», «NOV . 26» and a title split by the letterhead's
    column now prove the id's date; a «Date:» line printing another complete date refuses the page even when the id's
    date stands further down.
  - Graded on a fresh held-out sample of 22 older decisions: the rule as first built kept 21 against 0 before (the
    22nd labels its page «APPLICATION:», accepted since: 14 proven, 8 🟡); no wrong decision proven except the
    inherent pair of two decisions of one day in one folder (page 1 prints no running number); every other official
    document refused.
- **The Policy Manual history** (K044b) - `check --pm-history`, opt-in network. A draft that cites a USCIS Policy
  Manual chapter by its address alone, with no quotation, was invisible to every check when USCIS changed that
  chapter - even when the whole regime it argues switched between the copy on disk and the filing. USCIS dates every
  change on one page (https://www.uscis.gov/policy-manual/updates), naming the chapters each one touched. Now:
  - with the flag, `check` reads that page (robots.txt first, 10-11 s apart, ONE request a week) into
    `.krokai/pm-updates.json`; every later `check` reads it offline;
  - for each chapter the drafts cite - or link by its page's URL - it lists the entries dated after the copy's own
    «Current as of» and after each draft's dates, each tagged («after your copy», «after <draft>'s sent day ...»,
    «in your copy» for a copy newer than the filing) with the entry's own title and, in REPORT.md, the alert's link;
  - a draft's dates come from casefile.json, never from its words: `"filed": [{"date": "YYYY-MM-DD", "kind":
    "received"}]`, kinds received / sent / planned / decided; entries after every citing draft's decision are
    counted, not listed; a bad date or kind is named and left out;
  - what it cannot see is printed each run: a change made without a dated entry, which section moved or for which
    category, whether the guidance governs at filing or at decision (the alert says), memoranda, and the Policy
    Manual mentions it could not place. An advisory: never a verdict, a label beside a quotation or the exit code.
- **AAO non-precedent decisions are a citation kind** (K042b). EB-1A / EB-1B / NIW / O-1 drafts and AI chats cite
  them by uscis.gov's file id (`OCT282099_05B2203`) or by the caption number page 1 prints (`In Re: 99999999`); krokai
  had no address, no label, no download and no existence check for them. Now:
  - the us-immigration pack reads both as addresses - a file IS the decision when its NAME carries the id, or when
    page 1 prints the caption (a decision that cites another caption further down is not it), so a quotation cited
    by the id is read at that decision's file;
  - `check` prints a block (REPORT.md, result.json `aao`) that quotes uscis.gov's own words for what such a decision
    is - «binding on the parties involved in the case, but do not create or modify USCIS policy or practice» - with
    each cited decision, its category and date read off the id, and whether a file in your sources is it; never a
    verdict or the exit code;
  - `krokai fetch-aao <ID>` builds the URL from the id (the folders of B2 / B3 / B5 / D8, the year in the id),
    reads robots.txt first, waits uscis.gov's Crawl-delay, and keeps the PDF only when its own page 1 prints the
    non-precedent title, the id's date and the category - never the form number, which the decisions' OCR text
    layers misread («1-140»);
  - `check --aao` (network, opt-in) asks uscis.gov with a HEAD whether each cited id is at the URL krokai builds,
    10-11 s apart, kept in `.krokai/aao.json` for later checks. A 404 reads «not at the address krokai builds» and
    names the causes - a typo, another folder or year, a decision not posted yet (the measured decisions were
    posted 23-79 days after their date) - never «does not exist».
- **The AAO kind's self-tests now fail when one of its rules breaks** (K042c). Seven more pins - robots.txt read
  first, the run's limits (a 503 stops the run, at most 20 requests), the second look a week later, `fetch-aao` end
  to end, `--aao` as the only way to the network, the REPORT.md section, a caption read off a file name - and each
  of 38 deliberate breakages of the kind turns its own pins red. A caption number now also binds a file named
  «AAO_InRe_<number>.pdf» (the rule wanted no letter before «in re»). `AGENTS.md` and the matter's assistant
  block list `fetch-aao`; `AGENTS.md` lists `check --aao` and says what such a decision is.
- **`krokai agents --petition <category> --criterion <id>` prints the research protocol for one criterion**
  (K267): which law to fetch (the category's addresses, and the rule on eligibility at filing with krokai's own
  download line), the commands in their order - dates, the petition workspace, the bank, the research log, AAO
  decisions cited as non-precedent in uscis.gov's words, the check - the mistakes to look for in your own draft
  (field drift, a comparator of another occupation, measure or year, a self-serving source, popularity with no
  comparator, impact inside the employer only, an invitation for the achievement, letters as the cornerstone,
  facts after filing, a non-precedent decision cited as binding, law words not from the bank; national
  importance borrowed, for the NIW) and when to stop. It is generated from the category data, never typed: the
  self-test parses every command it prints with krokai's own parser and finds no address the category file does
  not name, for every category and criterion. No law words and no examples: an example quoted from memory is
  what krokai exists to catch.
- **`check` names a sentence that states an act its exhibits show only as the stage before it** (K222b): «I
  participated» over an invitation, «I received the medal» over a nomination letter, «featured in the media» over
  the company's own press release - the line USCIS draws (Policy Manual, Volume 6, Part F, Chapter 2; REPORT.md
  quotes its words). Every sentence of a tier A / B draft that cites an exhibit and carries an act word is read
  against the text krokai read from the files named with each id it cites; the draft's own exhibit-list rows of
  those ids give the stage only (a scanned request letter has no text; its list row does) and never show the act -
  a caption the drafter wrote is the claim, not its evidence. An advisory - one console line, a REPORT.md section,
  result.json «exhibit_stages» - never a verdict or the exit code. Three closed pairs of word lists, measured before
  the build: on an encyclopedia set nobody tuned the rule on, a seeded 40 of its 218 fires read by hand held 25
  right; on three real filed documents it named two sentences, both right, and stayed quiet on the other 55 with an
  act word. A completion phrase («thank you for reviewing», a certificate of participation) is the act shown;
  «thank you in advance for reviewing» is still a request. The word lists are closed: an act or a stage in other
  words is not seen. A quiet sentence says why - the act shown (with the word that showed it and the exhibit it
  stands in), no stage word, or the act word negated, counted as nothing or governing the stage; a sentence whose
  exhibits gave no text is «not compared», never quiet, with each exhibit's state (no file named with the id, no
  text, not read); a picture or a format krokai does not read as text is no text, never its decoded bytes; an
  exhibit krokai could not read is named beside the sentence it touches. A cell or line that is nothing but its
  exhibit ids is not a sentence. Outside reviewers read the build; their fixes are in this entry (K222d), and the
  rule itself is pinned to the version that was measured - a change to it fails the self-test until it is measured
  again.
- **`check` survives a bad «exhibits» entry and an advisory that fails** (K222d): a null, a number or an empty name
  in casefile.json «exhibits» is dropped and a bare string is read as one folder - a null used to crash `check`
  before any report was written. An advisory beside the verdicts (exhibit quotations, figures, stages,
  subsections) that raises is named in one 🔴 console line and in REPORT.md; the verdicts and the exit code stand.
- **`check` names support letters that share long runs of the same words** (K268b, K268c): letters signed by
  different people that repeat each other's sentences invite the question who wrote them. Each exhibit whose caption
  in a tier A / B draft's own exhibit list names a letter (of recommendation, reference or support, a testimonial, an
  expert opinion; «Letter from ...» unless the caption names an invitation, a request, a confirmation ...) is read
  from the files named with its id and compared word for word with every other letter, each script on its own side.
  A pair is named when one shared run is 16 words or longer, or runs of 8+ words cover a fifth of the smaller letter;
  a longest run of 12-15 words is counted only; two files holding half of the smaller one's words in order are one
  line per pair of letters - the same text under two ids (a letter filed twice, or one letter signed by two people).
  What repeats by design is set aside first and counted, never hidden: the filer's exhibit stamp and page numbers, a
  translator's certificate, letterhead and contact lines (a line that opens with «address:» too), a closing sentence
  that offers to answer questions («please contact me»). A word a PDF split in two still matches. An advisory - one
  console line, a REPORT.md section with the shared words, result.json «letters_shared» - never a verdict or the exit
  code, and never a claim about who wrote a letter. Measured on one real matter's letters before the build: one pair
  of letters by different signers shared a claim of more than twenty words, and that pair alone is named. It cannot
  see paraphrase, a scanned letter (named, not read), or a letter no exhibit list describes as one.
- **The petition's criteria, declared on its sections - `krokai petition init`, `choose`, `confirm`, `status`.** A
  section of a petition letter now says, in its krokai block, which criteria it argues (`argues:`), on what evidence
  (`evidence:`) and under which banked rule (`rule:`) - one legal element may be argued in several sections and one
  section may argue several, as a real letter does. `init <category>` starts a workspace with every criterion of the
  category a candidate (or sets the category of a workspace `split` made); `choose <criterion> --evidence <ids>
  [--section <file>]` declares a section - a new one, or an existing one of a split letter - and writes nothing when
  any id is unknown: evidence counts only where the matter holds it, an exhibit file under «exhibits» or a fact of the
  fact bank (a listed exhibit with no file is a promise, not evidence). `status` prints per criterion where it is
  argued, on what, which bank entries hold its rule, the criteria count against the category's threshold, the NIW
  prongs and base, and what is missing before filing; `status <criterion>` prints the rule's words FROM THE BANK with
  the law file's dates - never retyped - and, where none is banked, a ready `bank add` whose anchors come from the
  paragraph the subsection reader locates in your own copy (checked against `bank add`'s own search first, with
  `--to-nth` where the paragraph's closing words repeat). `confirm` records that a section's summary says what it
  argues now, and that a holistic section (final merits, a conclusion) is written from others' summaries; `status`
  names either once it changes. `close` gains [11]: red while the letter does not hold a section as it stands now.
  Measured on a copy of a real NIW letter split into nine sections: all nine declared from the exhibit ids their own
  text cites, the letter text and the assembled bytes unchanged.
- **A petition letter kept as section files - `krokai petition split` and `krokai petition assemble`.** A letter
  drafted in one piece cannot be worked one argument at a time; kept as sections, it can. `split <letter> --at <line>
  ...` cuts an existing .md / .txt letter at the starts of the given lines into `<tier A>/petition/sections/` and
  writes the manifest `petition.json` (the order, and where each section stands in the letter); the letter stays where
  it is. `assemble` joins the sections in that order with nothing added between them and writes the letter back - and
  refuses, writing nothing, on: a section that does not end with a line break (its last line would glue to the next
  heading), a footnote label defined in two sections (markdown keeps one definition), a letter changed by hand since
  the last assembly (never written over), a section the order names but the folder lacks or a section file the order
  does not name (a part silently left out), a byte-order mark at the start of a later section, a malformed section
  block. A section may open with a `<!-- krokai:section ... -->` block for notes about it: `assemble` strips it, and
  `check`, `coverage` and `close` do not read it as letter text - in a sections folder only; anywhere else, and for
  `gate`, it is text. While the letter holds a section's bytes at the place the assembly recorded (a byte comparison,
  never trust in the record), `check` reads the letter and not that section, and says so in one line; an edited section
  is read again on its own. Measured before it was built, on a copy of a real petition letter: the letter argues one
  legal element across several parts, so a section is not a criterion (choosing criteria and the status view come
  next), and a check of a section alone gives the same verdicts but other citation labels for about one quotation in
  twenty - the reading that counts is the assembled letter's. On the same copy, split into nine sections and
  assembled back: the same bytes, and `check` on the letter with its sections beside it equals `check` on the letter
  alone in every result field.
- **Petition categories as data - `krokai library --category`.** Six files in a new `petitions/` folder (EB-1A,
  EB-1B, EB-2 with a national interest waiver, O-1A, O-1B arts, O-1B motion picture or television) name the law each
  category rests on - the statute, the regulation's definition, criteria list, threshold and comparable evidence, the
  Policy Manual chapters, and for the waiver the decision and its three prongs - as addresses with labels of at most
  five words, never the law's text. Every address was read off copies downloaded from the publishers the same day, and
  `krokai library --category <id>` reads each one against YOUR copies with the subsection check: «exists», «absent»
  (renumbered by the publisher, or the file is wrong - exit 1), «not downloaded» (`--suggest-fetches --category <id>`
  prints the downloads), or «shared» - the check reads two different paragraphs at one place, so at least one is
  misread; measured on the regulation's letter paragraph «(i)» read as a roman numeral and on a second-level «(5)»
  found at an italic fifth-level «( 5 )». Why: memory is not a source - measured, a model put the waiver one level too
  high, and the outstanding-researcher list most drafts repeat lacks the comparable-evidence paragraph the current
  regulation has.
- **The dates the assistant drafts from - `krokai dates`, `krokai research`.** krokai wrote when each law file was
  downloaded and when `library --refresh --apply` last confirmed it at the publisher, and showed neither: no command
  printed them, and a web search left no date at all - so a model drafting a petition had only its training data to
  tell it how current the law was. `krokai dates` (offline) lists, per law file, the download day, the publisher's own
  «as of», the last day the publisher's text was confirmed unchanged, and a newer edition known (an older edition on
  disk, or one a refresh saw and did not take in); `krokai dates <draft>` adds the draft's «law as of» - the oldest of
  those days among the law files the last `check` found its quotations in. `krokai research add "<what was searched>"
  --where … --found …` records a web search for law or decisions; the tool stamps the time (UTC) and the version, and
  `krokai research` lists the log. Every `library --refresh` run now also writes `refresh.json` beside its report, so a
  run without `--apply` is a dated confirmation too. The SessionStart hook states these dates as facts, the assistant
  block sends the model to `dates` before it relies on the law, and `close` [10] names law not confirmed at the
  publisher within 20 days - advisory, never the exit code. A USCIS Policy Manual page's «Current as of» is the date of
  the manual's newest update, anywhere in it: `dates` says so rather than call it the day the chapter changed.
- **A cited regulation is held to the date of your copy - `check --ecfr`.** A law folder is a snapshot: a quotation of
  a CFR section amended, corrected or removed since the copy was saved read VERIFIED with nothing beside it - measured
  on a real matter's filed papers, half of one paper's cited CFR sections carried a change eCFR lists after the copy
  the check read, one of them a removed section. `check --ecfr` asks eCFR's own lists (robots.txt first, a random
  3-11 s between requests; only title and part numbers leave the machine) and names, per cited section, what they list
  after your copy's date: a version whose amendment or issue date is later, a section whose newest version is a
  REMOVAL (said even when the removal is older than the copy; a section listed again after it is not red), a
  correction made later to an error the copy held. A copy's date is the download register's (an eCFR point-in-time
  URL), one the publisher prints, or an annual print's own revision day (titles 1-16 January 1, 17-27 April 1, 28-41
  July 1, 42-50 October 1, govinfo's cycle); with none, the file's write time bounds it and the line says the copy's own
  date is unknown - a date is never read from a file name. The newest dated copy of a section decides, and an undated
  copy saved later is named beside it; a quotation found only in an older copy is named with the changes after that
  copy. Every page of a long versions list is read (eCFR answers 1 000 versions a page), and a list read in part, a
  corrections list not asked, or eCFR's lists current through a day before the copy's date never read as «no change»;
  a lettered part cited in upper case is matched to eCFR's lower case. The version eCFR's record of a section begins
  with (its history reaches back to January 2017) is never named a change, and a copy older than that start is not
  «no change»; a section added later keeps its first version as a change; the newest change before an undated copy
  is named by its kind - a non-substantive revision by the day it was issued, not the amendment date it keeps from the
  text it revises. The heading counts «sections of the CFR» and names their titles. A redirect, a refusal, a 429 or a server
  error stops the run; a title eCFR is reprocessing is not asked. The answers are kept in `.krokai/ecfr.json`: every
  later `check` repeats the lines offline with the lists' age, and past a week never says «no change». Console (with
  eCFR's own words on verifying and on temporary rules), REPORT.md «Cited regulations against eCFR's change lists»,
  result.json `currency`; never a verdict or the exit code, also when the cache cannot be written or the check itself
  fails - eCFR lists sections, not paragraphs, and the line says the cited paragraph may be untouched.
- **The subsection a citation names is read against the cited section on disk.** The address of a law citation
  stopped at the CFR part, the U.S.C. section and the Policy Manual chapter, so the path after it - the part a model
  most often invents - was never read: a quotation under an invented «§ 997.3(b)(99)», or under the existing but
  wrong «(b)(1)(iv)», read VERIFIED and MATCHED. Now `check` reads every law citation with a path in a tier A / B
  draft, quoted or not, against the section's own text (found by its own heading, never in a decision that quotes
  it): a path no copy prints is named with the deepest part that stands, and a quotation whose words stand in
  another subsection of the cited section is named with the subsection they stand in. A section with no copy on disk
  is «not checked», never absent. The reader tries every occurrence of every marker (a table of contents printed
  inside a section, eCFR's italic «( 1 )», «(i)» as a letter or a numeral, a stray sibling in running text,
  irregular statutory levels) - measured on six filed papers, it called none of their cited paths absent. Advisory
  like the pincite: one console line, REPORT.md «Subsection not in the cited section», result.json `subsections`;
  never a verdict, never the exit code. Whether the cited subsection says what the sentence claims stays a human's
  question. Measured again on the criteria lists of five petition categories, cited off copies downloaded the same
  day, it still read a paragraph past its end three ways, now closed: an italic fifth-level item «( 4 )» ended a
  second-level «(3)» (so the fourth criterion on of a list nested there read absent), a cross-reference in a
  severability clause («… (o)(11), and (p)(13) of this section») was read as a paragraph, and a statutory list item
  opening lower-case («…; (B) an alien having …») did not end the item before it (so an invented clause under one
  item stood in the next).
- **A figure a sentence states is held to the one exhibit it cites.** A sentence like «her salary is $178,000
  (Exhibit C-7)» was checked by nothing unless it carried a fact-bank marker `[F-nnn]` - and no real draft we
  measured carries one. Now `check` takes each sentence of a tier A / B draft that cites exactly one exhibit and
  carries no marker, and looks for its dates, amounts and numbers in the text of that exhibit's file(s) under
  casefile.json «exhibits», in any shape («$4.35M» = «$4,350,000», «05/14/2023» = «May 14, 2023»). A figure its
  exhibit does not hold is named on one console line (`EXHIBIT FIGURES`), in a REPORT.md section and in
  result.json `exhibit_figures` - never a verdict, never the exit code. Not compared, on purpose: table rows, a
  sentence citing two exhibits (a range «D12–D17» counts as every exhibit inside it), numbers below 10, a floor
  «250+», a page count or page reference; an exhibit with a picture page, no text layer or no file is counted as not
  compared, never «not in it». Measured before it was built, on copies of two real documents: right 21 times of 28
  on a petition letter (swapped course hours, a founding year the minutes date otherwise, exhibits that are other
  documents), 4 of 8 on a filed petition; a fire can still be another clause's date, a capture date, an id's digits
  or the drafter's own projection, and it cannot see a value swapped inside one exhibit - bank a slice with
  `krokai facts add` for that.
- **A matter that does not load a shipped pack is told so.** An existing casefile.json keeps the list it was
  written with. When the drafts cite law of a kind a shipped pack knows and the matter does not load it, `check`
  prints one `PACK NOT LOADED` line per pack, REPORT.md opens with «Citation packs this matter does not load»
  (the pack, how many such citations, how many quotations stand near one) and result.json carries
  `packs_not_loaded`; a miss attached to such a citation names it and the pack instead of «not attached» /
  «evidentiary». `doctor` lists the shipped packs a matter does not load. Never a verdict or the exit code.

### Documentation
- **The README opens as a product page in five languages.** One table (pain, problem, value, solution, price),
  an answer to «AI without hallucinations?» that quotes the study of tools sold as «hallucination-free», a use case
  built from a real `check` run on an EB-2 NIW demo letter (8 CFR 204.5, *Matter of Dhanasar*), and «What it checks
  today»; the evidence and the Ninth Circuit example follow the FAQ. New: `README.es.md` (Spanish) and
  `README.hi.md` (Hindi); the Russian and Chinese versions follow the new order. The language links are absolute
  URLs, because PyPI does not resolve a README's relative links. The documentation checks of `selftest` read the
  two new translations too: the detector counts, placeholders, relative links, anchors, the one microdata item and
  the set of outside links each must share with the English page.
- **Every link of the README opens on PyPI too.** PyPI shows the README and resolves none of its relative links
  (pypa/readme_renderer issue #163), so the install guides, the feature list, AGENTS.md, the issues, the
  discussions and the private security report were 404s on the package page. All five READMEs now link them by
  absolute URL to `main`; in-page `#` links stay as they are, because the renderer PyPI runs gives headings the
  ids GitHub does. Fixed on the way: the Hindi README's links to five of its own headings were dead on GitHub -
  written without the vowel signs, which the documentation check dropped from a heading's id too. `selftest` now
  refuses a relative link in a README, follows every link into this repository - from the shipped documents and
  from `pyproject.toml`'s project URLs, which PyPI shows beside the README - to a file or folder that exists, on
  `main`, with its `#anchor` naming a heading of the target, and builds a heading's id as GitHub does (combining
  marks kept).
- **The front page claims only what the tool does.** Outside reviewers read the new page; each accepted point was
  re-checked against its source before the edit, in all five languages: what `check` compares is quotations of
  45 characters or more (shorter phrases are listed as not examined); the once-a-day version check is named beside
  «nothing of yours leaves»; the hallucination study is described as what it measured (legal-research tools, early
  2024); the court records and the case database are quoted as their sources print them on 9 December 2026; and
  the 8 CFR 245 example was re-measured with `fetch.revision_diff` on govinfo's 2024 and 2025 annual editions -
  69 sentences gone, and «alien» replaced by «noncitizen» in § 245.23 only, not throughout the part (the same
  correction is noted in the docstrings of `fetch` and `appendix`). New: a legend of the tiers under the demo, a
  «Coming next» list marked as not in the tool yet, three more rows of prior art; one install section instead of two.

### Changed
- **A sentence with several `[F-nnn]` markers: each marker holds the part of the sentence it closes** (K271c). The
  fact check held every marker to the whole sentence, so «$X [F-1] tops the mean of $Y [F-2].» read both figures
  against both slices - two red verdicts for two banked figures, and the same two when the figures were swapped, so
  the red told nothing; one marker `[F-1, F-2]` holds the sentence to both slices together and reads a swapped pair
  green. Now each marker holds the text from the marker before it (or the sentence start) to itself, the text after
  the last marker going to the last one - a citation inside a sentence supports the part it follows. Never stricter
  than before: each part lies inside the sentence. A figure that stands in another marker's slice of the same
  sentence is named so («a swapped pair reads so»); a sentence with one marker is held as before.
- **Imports are held to layers, and a new upward import fails the self-test** (K194, K194b; no behaviour change).
  Imports placed inside functions had hidden one import cycle through most of the package. `selftest` now reads every module
  with `ast` - module level, inside functions and `__import__` alike - against a table of layers (primitives,
  reading files, the text model, judgement, the world outside, commands) and a baseline of the imports that pointed up
  the day it was written; the baseline may only shrink, so a paid debt cannot come back unseen.
  Names that commands owned and other modules borrowed moved to modules of their own - the tool-output stamp and
  the CLAUDE.md block fences (`sentinel`), the folder walker (`walker`), which files are drafts and how one is read
  (`drafts`), the law register's reader and writer with the library index's record of older editions (`register`),
  the one constructor of a matter's corpus (now beside the corpus), the USC <-> INA section map (`citations`), the
  inbox and the save-by-hand advice (beside the download suggestions), how this copy was installed (`layout`), the
  exhibit-id grammar (`exhibit_ids`) - and every old import path still works. The baseline is empty now: any import
  that points up fails the self-test. With
  imports inside functions counted, no import cycle is left but the one the self-test and the command line make by
  design (each imports the other).
- **`close` says ALL CLEAR only when a `check` read the filed documents as they are now.** Its last line was a bare
  «ALL CLEAR» printed by eight mechanical checks (queue, index, sidecars, gate, bank ledger, inventory, markers,
  placeholders), none of which reads a quotation - so it came after a `check` that never ran, or one that stopped on
  an empty corpus (`check --strict` exit 2, then `close` exit 0). Every `check` now leaves `.krokai/last_check.json`
  in the matter (when, the sha256 of each draft as it was read, what it could not read, the tier A + B counts; names,
  hashes and counts only), a run that stops included, and `close` gets a ninth line: a filed (tier A) document that
  holds a quotation, with no check behind its current bytes - no record, a stopped run, changed or added since, left
  out by `--only` / `--tiers` - refuses the round (exit 1) and is named; a check that read them all and flagged some
  quotations or could not check some is named in yellow and never gated (which verdicts block a filing is one decision
  for every surface, still open), and the last line then says the quotations are not all clear instead of ALL CLEAR.
  A document is matched by its bytes, so a version folder copied unchanged stays checked; a document with no quotation
  asks for no check (a fresh matter's empty quote bank). Two silent branches of `close` speak now: [6] names an
  inventory that could not run (yellow, as [6] always is) instead of printing nothing, and [7] refuses when the marker
  record cannot be read - the gate that names a marker written away could not run - and the next `check` replaces such
  a record even when no marker is left.
- **The legal appendix re-verifies each banked quotation in the file it cites, not anywhere in the library.**
  `appendix` asked a global `check` and used the entry's address for the heading only, so when a regulation was
  amended and its old words survived in another document - a Federal Register rule that once printed it, an agency
  reprint, a manual - the entry still read «Verified: VERIFIED (fresh)» under the regulation's citation, and
  `appendix --strict` exited 0 (README feature 11 promised the opposite). On a 444-file law shelf, 968 of 9 111
  regulation sentences also stand verbatim in another document. Binding through the address layer alone would not
  help: it is soft by design (a chapter that names a part three times may hold it) and takes the other document for
  the rule in 968 of 977 such cases. Each entry is now bound to the file its «On disk» cell names (the file
  `bank add` sliced it from: a path from the matter root with either slash, an absolute path, or a file name only one
  library file carries), which must also be a file of the address it cites; an entry with no usable cell falls back
  to the current files of its address, printed as the weaker binding («Bound by»). The words are asked in that file;
  an entry whose words are not there, whose cited file is another rule's, that cites no rule, or whose guidance names
  no file goes to a new section «Not in the cited source» with both facts - «At the cited source» and «Text: VERIFIED
  in <the other file>». A file the law register marks superseded is followed to the edition in force; words found only
  in the old edition are excluded as such, the edition named, never called wrong law (an amendment can govern only
  filings postmarked after it). A USCIS memo stamped «This policy memo has been partially or fully superseded by the
  USCIS Policy Manual» is excluded with the stamp quoted; a guidance file changed since banking whose words still
  stand gets a note. `--json` adds `by_binding`, `bound_by` and `not_at_source` (`by_verdict` stays the whole
  library's verdict); every exclusion counts in `excluded`, so `--strict` exits 1.
- **A new matter loads every citation pack that ships.** `krokai init` wrote `"citation_packs": ["us-federal"]`, so
  in a USCIS petition every I&N Dec., USCIS Policy Manual and Policy Alert citation was a string no pack knew: a
  quotation beside one got no address, a miss beside one read «not attached» or «evidentiary - no legal citation
  anywhere near it», and Policy Manual pages that print their own official title left the corpus as notes. `init`
  now writes `us-federal`, `us-immigration`, `us-tax` and `us-california`; a casefile.json without the key gets the
  same. Measured on six real filed papers (801 quotations): under `us-federal` alone 108 of them moved against
  `us-federal` + `us-immigration` (42 addresses lost, six «🔴 legal, the source IS on this disk» misses filed as
  evidence); all four packs instead of those two moved none and took the same time.
- **Every command that reads the corpus starts faster.** A warm build of a 437-file law shelf took 16.4 s and now
  takes under 4 s (one `quote` 18.4 s -> 5 s); a 309-file case corpus 11.8 s, now about 7.5 s (one desktop, same files, the same three indexes
  byte for byte). The text with no link syntax in it is no longer scanned four times for links, letters and digits
  are folded at C speed (the same string over every Unicode code point, checked on every supported Python), a PDF's
  form fields and page count are kept beside its text instead of re-opening the PDF on every run, and the
  letters-only and hyphen-healed indexes are built only when a lookup needs them. A run that reads its PDFs from the cache
  no longer imports a PDF engine at all: PyMuPDF 2.0's import alone takes about a second and starts onnxruntime with
  some ninety threads, which on a laptop's few cores slowed the whole run.

### Fixed
- **A quotation's citations are read where it stands quoted.** `check` found a quotation in the draft by its first 60
  characters and read its references, its attachment, the kind of a miss, its address and its pincite at the FIRST
  place those characters stood - quoted or not. A drafter who paraphrased a source before quoting it, or quoted a
  longer passage before a part of it, got the row read at the wrong place: «no legal citation anywhere near it» while
  the exhibit reference stood right before the quotation, or another paragraph's regulation as the address; a letter
  kept as sections and the same letter assembled disagreed on these rows. The extractor now says where it found each
  quotation (`extract.quote_places`), and every reading is taken at its first quoted place. The list of quotations and
  their text verdicts are unchanged; the labels around them move, and so does an address verdict when the ring at the
  right place holds another citation - a statute named in the next sentence can now be read as the address of a
  quotation the drafter attributed to a memorandum (the ring's direction is a known open question). A quotation quoted
  twice in one file is still read at its first quoted place only.
- **The exhibit list reads a Markdown line as its page shows it.** `check-exhibits` took a list row written plain or
  in bold, but not one in single-asterisk or underscore italics (`*C-3 - Certificate of completion*`): a Google Docs
  export of a letter whose exhibit list is in italics lost those rows, their ids counted as «cited in a sentence», and
  the .docx of the same letter read the list. A list line or table cell now reads as the page renders it - CommonMark's
  backslash escapes undone and its emphasis dropped, through the same view the citation finder uses - so an italic id
  in an «Exhibit» column is read too. An italic sentence that cites an exhibit stays a citation: a row is still a line
  that opens with its id. The text `check` itself reads keeps a Google export's escapes, and there the reader took
  almost none of a list written `Exhibit A-1 \- …`; it takes every row now, for a check that reads the list's own
  descriptions.
- **An eCFR section downloaded with `krokai fetch` now answers to the citation it holds.** `fetch` names an eCFR
  download `title-8-part-204-section-204.5.xml`, and the CFR name rule failed on every such name: the title's number
  stood glued before «part204» in one form of the name, and the other form looked for «part204» where the name says
  «part 204». A part file still bound by its text; a file holding ONE section writes its own number once and bound to
  nothing - a verbatim quotation of 8 CFR 204.5(k)(2) read «address not in the corpus», a sentence in no file under
  that citation read «not in your sources folder. Download it» about a regulation on disk, and once a decision citing
  § 204.5 was in the sources too, the correct quotation read FOUND_ELSEWHERE, «points at» the decision. The name binds
  now; words that stand only in another document under that citation are still named FOUND_ELSEWHERE, at the
  regulation's file. Still open: a decision that names the part three times counts as a home of that part, so words
  that stand only in it read MATCHED under the regulation's citation.
- **A decision `fetch-precedent` verified is now compared by `check`.** It was saved into `<matter>/precedents/`, a
  folder no matter's `sources` named: the next `check` read none of it and called the decision just verified «not in
  your sources», and a new matter with nothing else on disk stopped at «The corpus is EMPTY». The verified decision
  now goes into the matter's first sources folder (`law/`), with its row in the library index, so `close` does not
  report it as unindexed; the same bytes already in the sources are not copied twice; a save outside `sources`
  (`--into`) is named; and the command no longer tells you to `intake` the file it files itself. In a matter made
  before this change, `check` names every file left in `precedents/` with the `fetch-precedent` command that files it.
  A decision that fails the party / subject / court check is still kept nowhere.
- **A quotation that stops before «, accompanied by proof …», «, until …», «, not to exceed …» is a truncation.**
  The Policy Manual's judging example reads «Peer reviewing for a scholarly journal, as evidenced by a request from
  the journal to the person to do the review, accompanied by proof that the review was actually completed»; quoted up
  to «review» it read VERIFIED - an invitation passed off as evidence of judging. The tail test knew conjunctions
  («unless», «except», «if» …) and no other kind of condition. It now also stops a quotation before «accompanied by»,
  «as evidenced by», «supported by», «together with», «so long as», «as long as», «until», «assuming», «not to
  exceed», «with the exception of», «excluding», «solely», «in the event», «no / not later than», «, and must / shall»
  and «must not» (TRUNCATED_CONDITION, the dropped words named), and before a carve-out in parentheses - «(other than
  …)», «(except …)», «(unless …)» - which it did not read for any word; a two-word aside such as «(if any)» stays
  clean. Each word was measured where a quotation can stop on 437 law files fetched from their publishers, and
  sampled fires were read: words that mostly narrow nothing («along with», «in addition to», «as demonstrated by»,
  «given that», «in the absence of», «without», «upon», «within») were left out. Six real filed papers: no quotation
  moved. The reading list's limit notes keep their own words.
- **A fact-bank marker is no longer read as an exhibit.** A draft sentence cites a banked fact as `[F-004]`
  (`krokai facts add` numbers its entries F-001, F-002 …), and the exhibit reader took «F-004» for exhibit F-4:
  `check-exhibits` listed every marker from F-004 on as an exhibit cited with no file and missing from the exhibit
  list, a file F-4 that no sentence cites counted as cited, `check` graded a sentence that carries a marker and names
  no exhibit WRONG_EXHIBIT («the sentence cites F-10»), and a quotation with a marker on its line read «attached to
  Exhibit F-5». The marker now has one syntax for both commands. An exhibit F-4 is still read after the word
  («(Exhibit F-4)», «[Exhibit F-4]»), bare («(F-4)») and in a range. Measured on a synthetic benchmark matter: nine
  phantom exhibit ids before, none after; real filed papers and their exhibit packages read the same before and after.
- **The PDF text cache can no longer serve a text that a fresh read of the file would not give.** Every quotation
  is compared with the cached text of a PDF, and the cache could hand back the wrong one without a sign - each case
  reproduced before the fix: half a text after an interrupted write (the entry was written in place), the OLD text of
  a same-size edit made within the same second (the key held whole seconds), the text one engine extracted after a
  second engine was installed (nothing in the key named the engines), a damaged entry with replacement characters in
  it, and on Linux one entry for `A.pdf` and `a.pdf`. A lone surrogate in an extraction made the write raise: the
  file was reported unreadable and, from the next run on, read as a PDF with no text at all. An entry now carries its
  length and a SHA-256 and is moved into place in one step; a read that does not check out is a miss, never a text;
  the key holds the nanosecond timestamp (and the inode-change time on Linux and macOS), the path as the file system
  compares it, and the installed engines with their versions. **The first run after the upgrade extracts every PDF
  once** (for 437 law files about two minutes on a fast desktop) - the old entries are no longer read; delete the
  `krokai-corpus-cache` folder in your temp directory to reclaim the space.

### Security
- **The PDF, Word and download extras now require versions with no known advisory**: pypdf 6.21.4, mammoth 1.11,
  requests 2.33; PyMuPDF skips 1.26.5 and 1.26.6. pip keeps an installed copy that still satisfies a minimum, so
  until now upgrading krokai could leave, for example, a pypdf missing seven high-severity fixes - a crafted PDF in
  a corpus or an exhibit folder could make a check loop forever or fill the memory. `pip install -U "krokai[all]"`
  now brings the fixed versions along. A copy run from a clone keeps whatever is installed - upgrade the engines
  there with `python -m pip install -U pypdf mammoth requests`. GitHub's Dependabot showed no alert for any of this:
  with minimums and no lockfile it does not know which version you have.

### Upgrading from 0.31.0

Measured on Windows on throwaway installs of 0.31.0 from PyPI, with pipx 1.20.0 and uv 0.13.14:

- Installed with pip: run `python -m krokai upgrade` (or `pip install -U krokai`). `krokai upgrade` run
  through the install's `krokai.exe` stops before pip, changes nothing and prints that command.
- Installed with pipx: run `pipx upgrade krokai`. 0.31.0's own `krokai upgrade` runs it from inside the
  `krokai.exe` it was started from, which Windows will not let pipx move: it ends in pipx's own traceback
  (`PermissionError`, WinError 32), and the install reads 0.32.0 afterwards all the same.
- Installed as a uv tool: `uv tool upgrade krokai`. 0.31.0's own `krokai upgrade` takes 0.32.0 too and
  prints «Failed to install entrypoint»; a later `uv tool upgrade krokai` says «Nothing to upgrade». A uv
  install pinned to a version (`uv tool install krokai==0.31.0`) stays on it, as uv's hint says; `uv tool
  install krokai@latest` takes the new release.
- The assistant block 0.31.0 wrote into a matter's CLAUDE.md is the one 0.32.0 writes: nothing to refresh.
- An installed 0.31.0 states this release by itself once it has been 24 hours on PyPI (one check a day at
  most; off with `KROKAI_UPDATE_CHECK=0`).

## [0.31.0] - 2026-12-07

Take this update if you quote law: on 0.30.0 a quotation whose first word is replaced by a common
word can read clean — «No alien shall …» quoted as «The alien shall …» reads TYPESETTING —
and a first or last word that differs names the next sentence's «and», «or», «not» as operator words
the quotation changed. What else changes for you, in short:

- `check` compares the pincite beside an I&N Dec. or Federal Register quotation with the page the
  source prints and names one that points elsewhere — never the verdict or the exit code.
- A quotation `check` cannot find in the law is classed by the reference attached to it (its line,
  its paragraph, a «Source:» line under it), no longer by any citation nearby; attached to an
  exhibit, it is asked of that exhibit's own file(s) under casefile.json «exhibits».
- More kinds of cited document have a citation address — Policy Alerts, a Policy Manual part, the
  AFM, SEVP guidance, Public Laws written «P.L.» or «PL», Revenue Procedures spelled out — and a new
  pack `us-california`.
- A source this install could not read is named beside the verdict it can change, with the command
  that makes it readable.
- On Windows a file another program holds for a moment no longer stops a command; a line break
  inside a Word paragraph no longer glues two words; the library index is never graded as a source.

### Added

- **A quotation `check` cannot find in the law, attached to an exhibit, is asked of that exhibit (K183).** Since
  K179b the row says «evidentiary - attached to Exhibit X» - and compared the words with nothing, so a quotation its
  own exhibit does not hold read as calmly as one it holds word for word. Now each such quotation is asked of the
  exhibit's own file(s) in the folders casefile.json «exhibits» names (found by the file name, as `facts add` finds
  them; only the exhibits attached to a NOT_FOUND quotation are read): each file on its own, the most favourable
  answer wins and its file is named - the words stand there, they DIFFER (ALTERED, OPERATOR, FRAGMENTS …, the
  difference shown), or they are not in its text; a picture page or an OCR layer is named beside a difference, and a
  file with no text is «not compared», never «not in it». REPORT.md prints it under the row's kind and in its own
  section, result.json as each row's `exhibit` and `exhibit_quotes`, the console one advisory line. The verdict, the
  exit code, the law corpus and the address never move; the kind's advice now points to «exhibits», no longer to
  listing the exhibits among the sources (evidence there joins the law's corpus and its addresses).

- **Seven more kinds of document a petition cites have a citation address (K090).** USCIS Policy Alerts
  (`PA-2026-09`), a Policy Manual part with no chapter (`9 USCIS-PM F`, `USCIS Policy Manual, Vol. 9, Pt. F` - its
  address is the part page and every chapter of that part on disk), the retired Adjudicator's Field Manual
  (`AFM 40.9.2`, `Chapter 40.9.2 of the Adjudicator's Field Manual`), SEVP policy guidance (`SEVP Policy Guidance
  1408-01`, `S7.2`, `PG 1408-01`), Public Laws written `Public Law 104-208`, `P.L. 104-208` or `PL 104-208`,
  `Revenue Procedure 2014-11` spelled out (`us-tax`), and a new pack `us-california` for the California Education
  Code (`Cal. Educ. Code § 94885`). Measured on a real matter's law register: 17 of its 79 norms had no address, so
  `intake` refused each with NO ADDRESS and a quotation of one was never tied to its file; now all 79 have one, the
  files bind by their own header or name, and a quotation of each reads MATCHED. A file NAMED for one Policy Alert
  whose own header names another is that other alert - the register had filed a copy of PA-2026-09 as «PA-2026-18».
- **`intake` names the pack that knows a citation the matter does not load** - «"Rev. Proc. 2014-11" is a citation
  of the us-tax pack, which this matter does not load: add "us-tax" to "citation_packs" …» - instead of «give
  --address (or a citation the packs recognise)». Nothing is filed.

### Fixed

- **A quotation whose first or last word differs is compared with the source's word in its place (K185).** `check`
  and `quote` compare a quotation with a window of the source that runs past it on both sides. When the first or last
  word differed, the whole overhang was taken as changed: every «and», «or», «not», «only» and section number of the
  next (or previous) sentence was named as an operator word the quotation changed - OPERATOR («the rule may be
  inverted») over words the quotation never held. Measured on 160 quotations of a law shelf with one edge word
  replaced: 148 read so (a word added at the end: 151). Worse and silent: a first word replaced by a common word
  («the») could align with that word in the previous sentence, the source's own first word dropped out of the
  comparison, and the quotation read TYPESETTING - clean - 71 times in 155; «No alien shall …» quoted as «The alien
  shall …» read clean in 27 of 42 such reversals. Now the words before the first and after the last aligned run are
  compared with as many source words next to it: a changed edge word reads ALTERED / PARTIAL, a reversed operator word
  at an edge reads OPERATOR naming that word (40 of those 42; a last operator word replaced by «the» 38 of 38, was 6),
  and no changed edge reads clean. An exhibit's answer (K183) is the same comparison. Left: a word ADDED at an edge is
  compared with the source word next to it, so an «and» right after the quotation can still be named (26 of 160).
- **A source line under a quotation now names its source (K184).** Since K179b the kind of a quotation `check` cannot
  find is read from the reference attached to it - and a «Source: …» or «Link: <URL>» line right under the words was
  not read, so the citation or exhibit entry it holds attached nothing: a fabricated law quotation over «Source:
  <citation>» read «🟡 not attached» instead of «🔴 legal, and the source IS on this disk», and a quotation of an
  exhibit over a link and its exhibit entry read «no legal citation anywhere near». Measured with the quotations the
  corpus DOES hold as the oracle (a citation beside them whose document holds the words is their own): a link line was
  where the rule missed the own citation of some of them. Now the paragraph right under a quotation attaches when it
  opens with a source label («Source:», «Link:», «URL:», «Citation:», «Available at», «Retrieved from»), whatever it
  holds - a citation, a URL that prints one, an exhibit entry (a law printout counts as its law); the row names it
  «in the source line under it», and a NOT_FOUND attached to an exhibit there is asked of that exhibit (K183). Not
  read as a source line: a signal before the citation («See …», «Accord …», «Cf. …» - support, not the source of a
  quotation).

- **A quotation of an exhibit no longer reads «🔴 legal, and the source IS on this disk» because a law citation stands
  nearby (K179b).** `check` decided that a quotation it cannot find quotes LAW when any legal citation stood within 400
  characters of it, and took any within 140 as its address. On real filed papers most quotations under that label were
  quotations of evidence - an article, an agency web page, a certificate - each named by an exhibit id on its own line,
  condemned by a citation in the next exhibit-list entry or another paragraph, and most of them stand word for word in
  their exhibits. Now the kind of miss and the address are asked of the reference ATTACHED to the quotation, as
  citation practice places it (Cornell LII, Basic Legal Citation § 6-200: citations «directly following … the
  quotation they identify»): its own line; else its paragraph; else a lead-in ending in «:» - or a heading that is
  nothing but a citation («## 3. 8 C.F.R. § 204.5(h)(3)») - before a quotation that opens its paragraph, and the
  paragraph under it when a reference heads it. A quotation the corpus HOLDS keeps its address from every citation
  within 140 characters, as before: asked of the attached ones only, a real petition lost MATCHED on most of its law
  quotations and one FOUND_ELSEWHERE that named a real misattribution. The nearest attached reference decides and
  a tie goes to the legal citation; a citation inside the quoted words never attaches; an exhibit whose own entry line
  carries a legal citation counts as that law. Attached to an exhibit, the miss reads «evidentiary - attached to
  Exhibit X», with the way to check it there (`krokai facts add --exhibit X …`, or the exhibit folder among the
  sources) and no address; attached to nothing while a legal citation on disk stands near, it reads the new «🟡 not
  attached to any citation», which names that citation and both fixes. Everything stays inside the 400-character
  ring, so a miss can leave 🔴 this way and never enter it; result.json carries each site's `attached` reference.
- **A file that only mentions a Public Law or a revenue procedure is no longer that document (K090).** The rules read
  the whole text, so a policy alert that cites Pub. L. 104-208 «was» the Act, and a revenue procedure that modifies
  Rev. Proc. 2013-9 «was» 2013-9; a file is now one by its own header (govinfo's «[104th Congress Public Law 208]»,
  IRS's «Rev. Proc. 2024-40 SECTION 1») or its name. The official copy of Rev. Proc. 2014-11 - named
  «Rev-Proc-2014-11-…», headed «Revenue Procedure 2014-11» - bound to no address before.

- **`check` compares the pincite beside a quotation with the page the source prints (K111b).** `quote` and `check`
  already named the printed page of every match («PDF page 2 of 5, printed page 297»), yet nothing compared it with
  the pincite the draft writes («21 I&N Dec. 296, 299»): the right words under a pincite to another page read
  VERIFIED and silent. Measured on six filed papers: 4 pincites could be compared and 1 was wrong - a decision's
  headnote, printed on its first page, quoted under the page of the opinion. EOIR's citation rule (Policy Manual,
  Part VII, Appendix G) asks for «the precise page number(s) on which the point appears». Now an I&N Dec. or Federal
  Register citation in a quotation's near ring, whose address names the file the words were found in, has its pincite
  read and compared per draft file: one `🔴 PINCITE` console line for tiers A+B, a REPORT.md section «Pincite and
  printed page disagree» for EVERY verdict (VERIFIED included) with both numbers, a 🟡 section for a passage that runs
  past its pincite, no pincite on a later page and a pincite before the first page, the state on a flagged row's
  «Found in» line, `pin` in result.json and a `pin` fact in READING-LIST.md. Never a verdict and never the exit code:
  a gate would reward deleting the pincite. The grammar was measured on 534 law files: spans with dropped digits
  («375-76», «805-06» are spliced back), footnotes, «at», several pins, six-digit Federal Register pages, and a pin
  must end at a terminator («, 3 CFR, 1959-1963 Comp.» is not one). A short form «21 I&N Dec. at 299» counts when its
  volume is bound and its page is one the file prints; a pincite in another paragraph is not this quotation's. New
  module `krokai/pincite.py` (stdlib only); `PackSet.find_positions(..., ends=True)` and
  `extract.citation_sites` share `citation_window`'s one locate-and-ring walk.

### Fixed

- **A file another program holds for a moment no longer stops a command on Windows (K107c).** Every write krokai
  makes is a temp file replaced onto the real name, and an intake moves a download into the library the same way.
  Windows refuses that while another program has the file open - an antivirus checking a file krokai wrote a
  moment ago, a sync client, a second krokai run, a reader - and krokai stopped with a traceback; an intake stopped
  half way left a law file in the library that the law register did not know. Now every replace, move and delete
  waits up to 5 seconds for the file, then stops with a message that names the file and, where Windows can tell,
  the program holding it (exit 2). A read-only file or a folder in the way is named at once. `intake` writes the
  register as soon as each file is filed, shows what it filed before the file it stopped on, and keeps a download
  in the inbox until the register knows it - the next intake takes it in. macOS and Linux are unchanged: a file
  open elsewhere never blocks a rename there.
- **A line break inside a Word paragraph no longer glues two words (K128).** A line break typed with Shift+Enter, a
  page or column break, a carriage return and an absolute-position tab vanished when krokai read a .docx - the Word
  engine's plain-text reading keeps text, tabs and paragraphs only - so «Title», a line break and «Location» read
  «TitleLocation»: a quotation across such a break could not match its source, and a citation right after one lost its
  word boundary. Each of them now reads as a line end (a tab for the position tab), in every reader of a Word file: law
  sources, drafts, `coverage`, the exhibit reconciliation and `gate`; the two standard-library readers also keep a
  no-break hyphen as «-». Nothing else in the text changes - measured on 260 Word files (a real matter's own and four
  libraries' test documents), where 262 of 645 break sites had glued two words.

- **A source this install could not read is named beside the verdict it can change (K089b).** On a bare
  `pip install krokai` (no PDF engine, no `mammoth`) a TRUE sentence of a PDF or Word source came back NOT FOUND -
  «the shape a fabrication makes» - and the file was named only in the corpus lines above the verdict, with no reason
  and no command; in `check` an uncited one read «evidentiary», and nothing on the row, in REPORT.md, in result.json or
  on the console said a source was never read. A matter whose only sources were unread PDFs got NOT FOUND from `quote`
  on 0 files and «really a path problem» from `check`; a broken-font PDF whose OCR cannot run here read «the cited
  source IS on disk … and these words are not in it». Now `quote` prints a 🟡 block under any flagged verdict naming
  each unread file with the reader's reason and the one command that makes it readable (a broken font: what stops OCR
  and the command that adds it); `check` gives REPORT.md a section «Sources this install could not read» above the
  verdict table, a 🟡 line under each flagged verdict section and a line on each flagged row, result.json
  `corpus_not_read` (file, why, do) and a per-row `sources_not_read` count, and one 🟡 console line; the address twin's
  advice for a cited unread file is the reader's own command for this install (it was a hard-coded
  `pip install "krokai[all]"`), and a cited file whose text is a kept cipher no longer reads «these words are not in
  it». An EMPTY corpus stops `quote` too, with `check`'s block and exit 2 (nothing could be searched - the code grep and
  ripgrep give an error); when the files are on disk but unread the block names each and drops «a path problem». The
  ladder's cause 1 and the assistant snippet's rung 1 name the case. Never a verdict and never the exit code: the
  verdicts are what the files that WERE read can prove.

- **The library index is no longer graded as a source (K053).** `krokai init` writes the library's index
  (`law/INDEX.md`, casefile.json `"library_index"`) into the sources folder, and the corpus read it as law: a draft that
  quoted an index row's «What it is» description as the regulation's words came back VERIFIED - or FOUND_ELSEWHERE,
  with the index named as the other source when the regulation itself was on disk - and the index's own prose read
  PUNCTUATION. With a bank entry, `close` [6] and `library --bank` counted the index as a downloaded source no bank
  entry covers, so [6] could never clear. Now the file `"library_index"` names is left out of the corpus whatever it
  holds, and so is a copy of the index (a file that opens with the index's own heading and table - an old index left
  behind after the setting moved). Both are named as left out with the reason - the console's corpus lines, REPORT.md,
  result.json - and are never offered as «perhaps a source»: `keep_sources` does not bring them back. A law file saved
  under the index's name is moved, or the setting is pointed elsewhere. `library` and `close` read the index as before.
  No rule on the word «index» in a name: a folder of law can hold a publisher's own index (EOIR's topical index), and a
  page saved from an address that ends in «/» is named `index.html`.

## [0.30.0] - 2026-12-06

Take this update even if you skip most: on every earlier version `gate` — the outbound check run
before a draft or a note is pasted into another AI — reads a Word file as the bytes of its ZIP
package, so a credential or a personal identifier inside a .docx leaves as «clean». What else
changes for you, in short:

- `check --courtlistener` (opt-in, network): every federal reporter citation is asked of
  CourtListener's citation lookup — a citation that names no decision, or one under another
  decision's name, is named before anything is filed. Only the citation numbers leave the machine.
- `library --refresh` (opt-in, network): names which law files have a newer edition at the
  publisher; `--apply` takes them in and a quotation of the old text reads SUPERSEDED EDITION.
- `gate`, `coverage`, `quote --file`, `brief` and `review` read Word files and PDFs as the
  documents they are; a file that cannot be read is NOT READ, loudly — never «clean».
- A USCIS Policy Manual chapter gets the `krokai fetch` command that downloads it.

### Fixed

- `check --courtlistener` after its first live answers (K043c-c). A page inside a decision is no longer a verified
  citation: CourtListener answers such a page with the decision that prints it as a star page, so a decision now
  counts only when one of its own citations is the one asked - otherwise a 🟡 line names the page the decision starts
  at (an answer cached by the previous build is asked again). Captions written the way practitioners write them no
  longer read 🔴: an agency's initials («INS v. Cardoza-Fonseca», «DHS v. Thuraissigiam» - CourtListener spells the
  agency out), the Bluebook's abbreviations («Dep't of Homeland Sec.», «Nat'l Ass'n»), an Attorney General or a
  Secretary of Homeland Security as a party - a government party never decides, every other party must agree with
  ONE decision; a two-letter surname counts («Ng v. Holder» is not «Nken v. Holder»). A short form after another
  case's citation takes no name; a name across a line break, «IN RE», «In re:» and «eBay» are read. Reporters-db's
  spellings are read («576 US 644», «Fed. Appx.», «S.Ct», «L.Ed.2d», «F.  4th», U.S. App. D.C., Vet. App.); «1,234»
  is never a volume and a page «1,234» is 1234. The console shows 20 red lines and says how many more (REPORT.md
  lists all); a cached answer names its date; the ✓ line names the citations with no name to compare. Requests: the
  vendor's minute counted from each answer and kept across runs, answers saved after each request, a 429's
  «Retry-After» read, a 5xx names the Thursday maintenance window. `krokai keys` lists COURTLISTENER_TOKEN and
  `--how` says the token is the user's own.

### Added

- **`check --courtlistener`: a federal case citation that names no decision is named before anything is filed.** Every 2026 sanctions order for AI-assisted filings starts with the same failure - a case citation that names no decision at all - and until now a federal reporter citation (`U.S.`, `S. Ct.`, `F.` to `F.4th`, `F. Supp.`, `F. App'x` ...) was checked by nothing. With the new opt-in flag, `check` asks CourtListener's citation lookup whether a decision sits at each one and whether it carries the name the draft gives; a citation it knows nothing about, or a real citation under another decision's name, gets a red line. Only the citation numbers leave the machine, never the draft's words; the token is the user's own (a free CourtListener account, kept where `krokai keys` keeps every key, never in the matter); answers are cached in the matter so a re-run asks nothing again; the service's limits are kept (60 citations a request, a minute apart, a 429 ends the run). A refusal, a throttle or a dead service reads NOT CHECKED, never a finding, and nothing here changes the exit code. Without the flag, `check` says how many federal citations it did not check.
- **`library --refresh` hardened before its first release (outside review of the new command).** A real change now
  reads as one when it sits in a short fragment («Filing fee: $500.» -> «$900.»), in a repeated sentence, in a
  sentence shaped like a publisher's date stamp, beside a `<main>` that holds only a heading, inside a `<nav>` that is
  not a list of links, or after a literal «<»: the words of the two texts must be equal before UNCHANGED, and a stamp
  is masked only when it fills its own element (measured on the saved pages: the Policy Manual's «Current as of» and
  OLRC's «Text contains those laws in effect through …» each stand alone). Identical bytes of a page with no text are
  NOT CHECKED; a page laid out anew (a cut download among them) and another document inside the same site menu read
  REVIEW, so `--apply` never takes them in. Redirects are followed by the refresh itself, one hop at a time - robots.txt
  asked and the pace kept for each; another host or a disallowed path is named with the command, never requested. A
  robots.txt that answers 429 stops the host for the run, and so does a 429 / 503 on a file; a group naming the HTTP
  library only restricts, a byte order mark no longer hides the rules, «%2A» in a rule matches a literal «*», and the
  `*` group's Crawl-delay is a floor. eCFR: each entry's own download date decides, no date reads NOT CHECKED, DATED
  needs a person (exit 1) and names today's command, and the titles list's `import_in_progress` stops the check. HTTP
  408 / 425 are «later», 451 a refusal; a download that raises is named and the run goes on; the report is written
  before `--apply` takes anything in; `--refresh` beside `--bank` / `--recipes` / `--suggest-fetches` is refused.
- **`krokai library --refresh` names which law files have a newer edition at the publisher; `--apply` takes them in.**
  A matter's law folder is a snapshot: a quotation of text the publisher has since revised still read VERIFIED, and
  refreshing meant `krokai fetch` + `krokai intake` per norm. The command downloads again every law file the register
  has a download record for - robots.txt of each host first, read the RFC 9309 way with krokai's own client (Python's
  own reader refused every page of uscis.gov, and before 3.13.14 / 3.14.5 it reads rules first-match), a random 3-11 s
  between two requests to one host and longer where the host asks (uscis.gov: 10 s) - into a staging folder, never
  your inbox. It compares the publisher's TEXT, not its bytes: a Policy Manual chapter's bytes changed with no change
  in text (14 of 14 chapters, nine days apart), and the site menu and the manual-wide «Current as of» date move on
  every chapter (9 of 27 chapters that looked changed were not). So it reads the page's single `<main>`
  (uscode.house.gov: its content block, the breadcrumb left out), masks only the publisher's edition stamps - a date
  in the law's own text stays a change - and names each file: UNCHANGED, NEW EDITION (with the words that changed),
  STALE COPY, REVIEW (it looks like another document), URL DEAD (with a download to try), REFUSED (the browser way
  out), or NOT CHECKED (and why). An eCFR point-in-time URL moves to the day eCFR says the title is current through
  (`up_to_date_as_of`) - the recorded URL returns its own day's text forever; eCFR's robots.txt asks automated
  clients not to fetch `/api/versioner/v1/full/`, so those files are named with the command for a download you ask
  for yourself. `--apply` takes each new edition in through `intake` (its revision report; the old edition is kept
  and marked SUPERSEDED, so a quotation of the old text reads SUPERSEDED EDITION) and records the check on the
  unchanged files. Exit 0 means every file was checked and is current. `suggest`, the recipes and
  `doctor --probe-sites` now name `up_to_date_as_of` for eCFR's `{DATE}`.

### Fixed

- **A Policy Manual chapter gets the command that downloads it, not a trip to the browser.** `suggest` built no URL
  for a USCIS Policy Manual citation and said «uscis.gov answers 403 to plain requests» - measured in September and
  not true now: `krokai fetch` saved every chapter of a random sample from all twelve volumes, the updates page and
  two policy memoranda, each stamped OFFICIAL, and the downloaded chapter turned an invented sentence cited to it from
  «not checked» into «the cited source IS on disk and these words are not in it». `check`'s «Download it» line,
  `quote`'s NOT FOUND ladder and `library --suggest-fetches` now print `krokai fetch "<the chapter's page>"` and the
  `krokai intake --address` that files it. The browser is the way out `fetch` itself names when a publisher refuses
  it (HTTP 401 / 403 or a bot wall): save the page into `.krokai/inbox` and run the same intake - filed UNKNOWN, as no
  download was recorded. The old advice said to save it into `law/`, where `intake` never looks.
- **The policy memoranda page moved.** The address `suggest` and `SITE-ACCESS.md` named answers HTTP 404; both now
  name `https://www.uscis.gov/legal-resources/policy-memoranda`, and a memorandum's PDF, found there, goes through
  `krokai fetch`.
- **`gate` reads a Word file, a PDF and every part of a package - never the bytes of a ZIP.** It opened every file
  as UTF-8 text, so a note holding an AWS-shaped access key read «outbound gate: clean», exit 0, as .docx where the
  same note as .md is BLOCKED - and so did the note as .xlsx, .pptx, .odt, a PDF's text and UTF-16 text (Notepad's
  «Unicode»). A Word, Excel, PowerPoint or OpenDocument file is now read part by part with the standard library, so a
  bare install reads it too: the runs of a paragraph are joined, and a key in a comment, a tracked deletion, a link's
  target, the document's properties or settings, a header, a footnote, a text box, alt text or an embedded workbook
  is found and its place named (`note.docx [comments]:1`) - places the page does not show, which leave with the file.
  Personal identifiers are looked for in the document's text, as for the same text saved as .md; secrets everywhere.
  A PDF's text layer is read, and its metadata, links and annotations when PyMuPDF is installed. Text is decoded as
  `check` decodes it (UTF-16 with or without a byte-order mark), its markup kept.
- **A file `gate` cannot read is NOT READ, exit 4 - never «clean».** A picture, a scan with no text layer, a damaged
  or encrypted package, a legacy .doc / .xls / .msg (its raw bytes are still searched for keys), a PDF on an install
  with no PDF engine, a path that is not a file (a traceback before). `quote --file`, `brief --file` / `--material`
  and `review --file` / `--material` read a Word file or a PDF as `check` does - a .docx reached the reviewers' brief
  as some 38 000 characters of ZIP bytes - and name a file they cannot read (exit 2).
- **`coverage` reads a Word draft as Word shows it.** It opened every draft as plain text, so a .docx - the format a
  petition is written in - was read as the bytes of its ZIP package: no citation was found, a rule the bank marks
  against you was never named as a mine, and `coverage --strict` exited 1 or 0 where the same text saved as .md
  exits 5. Measured on the .docx copies of two filed letters: 0 citations, where their Markdown twins give 2 and 25.
  A draft is now read as `check` reads it - a .docx, .docm, .dotx or .dotm through its Word reader, a text file in
  the encoding it was saved in (a .txt saved as Windows «ANSI» lost every «§» citation), a Markdown draft as its
  page shows (a Google Docs export's escapes such as `I\&N` and `safe\-harbour` made a quotation the bank holds
  verbatim read PARAPHRASE, and `*8 C.F.R.*` in italics hid its citation). On both filed letters the .docx and its
  Markdown twin now give the same mines, unapplied entries and paraphrases.
- **A draft `coverage` cannot read is named, and nothing is analysed.** A .docx on an install without `mammoth`
  (with the command that installs it), a damaged or password-protected .docx, a text file named .docx, a .doc, and
  a .pdf, .rtf or .odt (give it the .docx, .md or .txt the document was made from) each print «NOT READ» with the
  reason `check` gives, and `coverage` exits 3 with or without `--strict`. The findings cover the drafts you name
  as one set, so a report over the readable ones only would miss a mine in the unread one and call every entry it
  applies UNAPPLIED.

## [0.29.0] - 2026-12-05

The largest release so far: everything below reached `main` after 0.28.0, and most of it changes a verdict
about the sources an immigration filing cites. Re-run `krokai check` on any draft 0.28.0 graded before it is
filed - REPORT.md names the version that graded it. How to update: «Upgrading from 0.28.0» at the end of this
section. What changes for you, in short:

- A Policy Manual page saved from uscis.gov is only its own chapter. A quotation of a chapter you never
  downloaded no longer reads «the cited source IS on disk and these words are not in it» (the shape a
  fabrication makes) but «not in your sources folder - download it», and words of one chapter cited under
  another chapter's address no longer read as a match. Parts past L («8 USCIS-PM O.6») are addresses.
- A correct quotation of GPO's U.S. Code / CFR text or of a Federal Register PDF, typed with ordinary
  quotation marks and dashes, verifies instead of reading PUNCTUATION; so does one of a law page saved in
  windows-1252 (the Foreign Affairs Manual's pages) and one in a UTF-16 draft (Windows PowerShell's `>`).
- `check` reads every «I&N Dec.» citation against EOIR's own list of published decisions, offline, and names
  a wrong tribunal, year or name; it lists an unfilled «[filing date]» in a filed draft, and `close`
  refuses while one stands.
- A real .gov site is no longer refused as a lookalike; `fetch-precedent` no longer refuses the right
  decision; `doctor` ends `STATUS: LIMITED`, with the one command that fixes it, on an install that cannot
  download law or read a .docx or a PDF - a bare `pip install krokai`.

### Added

- **`check` names every unfilled template placeholder in a filed draft; `close` refuses while one stands.** An
  AI-written cover letter carried «Date: [filing date]» through four versions in a row and nothing in krokai looked
  for it - the `[MISSING: …]` / `[CONFLICT: …]` markers are the only brackets it read. Now `check` lists, for every
  filed draft (tier A), each placeholder with its file and line (a Word file: the words around it): a bracket whose
  words are all template words («[Date]», «[filing date]», «[CLIENT NAME]», «[City, State ZIP]», «[дата подачи]»), a
  bracketed instruction («[Insert …]»), a fill mark («[___]», «[●]», «[XX]»), TBD / TBA / TODO / FIXME, a blank «____»
  in prose, an X mask («XX/XX/XXXX»), Word's «Click or tap here to enter text.», «{{ field }}» and «lorem ipsum».
  Guides and notes (tiers B and C) are counted in one line each. Measured first on the law a real matter cites, so the
  shapes legal text carries are never taken: «[sic]», «[Reserved]», an alteration («[T]he», «[the beneficiary]»), a
  bracketed citation, a slip opinion's page blank («596 U.S. ___ (2022)», «___ F.3d ___», «at ___»), a signing line,
  a jurat, a table-of-contents leader. Inside a quotation a slot may be the source's own (the Policy Manual tells you
  to write «… FORM I-485 [receipt number] …»), so it is named with that doubt and never gated. Never in `check`'s exit
  code; `close` gets item [8]: it refuses while a filed draft carries a slot, an instruction, a fill mark, TBD or a Word
  prompt outside a quotation (a blank and an X mask are listed, never gated: a form, a redacted decision and a line
  dated by hand carry them too).
- **A flagged quotation whose words stand in a file the corpus left out now says so.** Since the corpus leaves out
  files whose names say they are our own writing (notes, memos, summaries, an «Analysis» or «Review» in the name) and
  a summary saved under a decision's name, a quotation of such a file came back NOT FOUND - or OPERATOR against
  another copy of the text - with no word that its words sit on the same disk. Measured on a real matter's law
  shelf: both copies of a Policy Manual chapter («Chapter 6 - Adjudicative Review») were left out by «Review», and a
  verbatim sentence of it read like a fabrication. `check` (REPORT.md, `result.json` `left_out`, a console count) and
  `quote` now name the left-out file and why it was left out, with what to do: keep it as a source
  (`keep_sources`) if it is the official text, or quote the primary text. The verdict never changes - a left-out
  file is not a source - and the tool's own reports and the drafts themselves are never named. The left-out files
  are read only when a quotation is flagged.
- **A citation whose file is on disk but left out by its name, or unreadable, is no longer «not in your sources
  folder. Download it».** The address layer named three kinds of left-out file (a bot wall, a scan without text, an
  empty file) and missed two: a file left out by its name and one its reader could not open. Each now gets its own
  advice (`keep_sources`, or installing the missing reader) instead of a download that would bring back the same file.
- **`check` reads every I&N Dec. citation against EOIR's own list of published decisions - offline.** A filed
  letter cited an Administrative Appeals Office precedent as the Board's - «(BIA <year>)» where EOIR's list and the
  decision's own PDF say AAO - and no check could see it: the decision was not on disk, and «Download it» named no
  place. krokai now ships an index of every precedent EOIR lists on its volume pages (8-30) and its DHS/AAO/INS
  page - name, volume, first page, tribunal, year, PDF - read from those pages with no model in between; the data
  file names each page and its sha256. `check` prints a block and a REPORT.md section: a citation whose tribunal,
  year or name differs from EOIR's list, with EOIR's caption and PDF; a page where no decision starts (a list can
  omit or misprint one, and the line says so); an EOIR ID number written as the page; two decisions at one address;
  a decision EOIR's two lists give two first pages; a decision EOIR prints with no first page of its own; and -
  never as «does not exist» - a decision newer than the index, a volume the index does not read, a volume not read.
  A ✓ names what it compared: the tribunal (by family, abbreviated or spelled out), the year EOIR gives for that
  tribunal, the name (a short one word for word, initials party by party); a citation that gives only an address,
  or a parenthetical that is no (tribunal year) - «(emphasis added)», «(citing …)» - is not counted as agreeing.
  Where EOIR's two lists disagree with each other, a citation that follows either is not called wrong; EOIR's own
  notes («Overruled by …», «vacated») are copied as EOIR prints them, beside an agreeing citation too. These lines
  never change the exit code: EOIR's lists disagree with EOIR's own headnotes in about one citation in a hundred.
- **Where to download a cited decision that is not on disk.** For an I&N decision, the `check` block, the
  «Download it» line and `library --suggest-fetches` now give `krokai fetch "<EOIR's PDF>"`, and
  `library --suggest-fetches` the `krokai intake --address` that files it - the PDF taken from EOIR's list, never
  built from the address. The «Download it» line also carries the rename a volume 8-22 PDF needs (it does not
  print its own citation) and, for an ID written as the page, the decision's real address.

### Fixed

- **`fetch-precedent` no longer calls the right decision «not the precedent you asked for».** A 1970 Board
  decision downloaded from EOIR was refused «THIS IS NOT THE PRECEDENT YOU ASKED FOR - 1 criterion missing: --court»,
  and the cause was taken for a scan. 130 downloads of EOIR's own decision PDFs (125 decisions, volumes 8-30, the
  old ones first) through this command, each asked for by the name EOIR lists, the court in its citation and a word
  every decision prints: 51 refusals of the right decision that way, 2 files scans. «BIA» stands in a decision
  of volumes 8-22 only inside other decisions' citations or inside a word («Arabian») - those volumes name the
  deciding body in a line of their own, «Decided by Board <date>» - so 36 of 100 such Board decisions had no «BIA»
  at all (and the same coincidence passes «BIA» on a decision of another body; the citation's tribunal is `check`'s
  to compare, against EOIR's list). The name typed as the help advised, «Smith, 12 I&N Dec. 205», stood in 3 of
  the 130: a decision prints its caption and its citation apart. 98 of the 130 are an OCR layer over a scan, where
  a name is what the OCR engine read (the listed name was not found in 21 of them - mostly letters the OCR misread, once a typo in EOIR's list). Now a criterion is read as `quote` reads a
  page (curly and straight apostrophes, dashes, a line-break hyphen); a refusal names what the text prints instead -
  the decision's own «Decided by …» or «Cite as … (BIA …)» line, the name standing without the citation - with
  the re-run that would match, and says when the text is an OCR layer; «THIS IS NOT THE PRECEDENT YOU ASKED FOR»
  stays for a miss in typeset text that nothing explains. A PDF with no usable text layer is named a scan, with the
  OCR advice. The same 130 files through the new code: 77 kept as before, 2 more kept, 49 refused with the reason,
  0 called another decision, the 2 scans named. Nothing refused is kept; the exit codes are unchanged. The
  `--party` and `--court` help say the same.

- **The reading list's limiter note names words that limit, and no longer names words that do not.** The note
  borrowed `check`'s list of limiting words, so it named «provided» wherever it stood - in a real matter's law library
  a proviso at most one time in three («as provided in», «information provided by», a U.S. Code note's «… Stat. 2080,
  provided that:») - named «but» in «including, but not limited to», «only» in «not only … but also», and the «other
  than» of a regulation that MENTIONS the phrase («The parenthetical phrase other than through no fault … shall be
  limited to:»), while «limited to», «solely», «exclusively», «so long as», «must not» and «in no event» had no word
  at all. The reading list now reads a vocabulary of its own: those words added, and a word skipped when the sentence
  around it shows it limits nothing - a mentioned phrase, a «provided» that is no proviso, a list «not limited to»,
  «not only», «may or may not», «as if», «absent from», USCIS's SAVE. Read on every sentence of two law libraries, its
  middle third «quoted» (229 514 quotations): 56 of the changed notes drawn at random were read, 55 right, 1 arguable.
  On six real papers: 3 notes of a filed petition now name «limited to» instead of the mentioned «other than», one
  «including, but not limited to» is no longer named, and no verdict, report line or exit code moved. `check`'s
  truncation verdicts keep their list unchanged.
- **The reading list no longer names a limiting word from another sentence across a heading.** The source text is
  read flat, and a sentence ended only at a full stop - so a markdown «## heading», a line that is one «*…*» /
  «**…**» run (a Policy Manual «*Special Considerations*»), or a short title line of a text without punctuation glued
  the sentence above it to the one below, and the limiter note said «earlier / later in the quoted words' own
  sentence» about a word of a different provision (on a filed petition: 3 of 23 notes). The raw lines are read before
  the text is flattened: a markdown heading is a unit of its own, a markdown block after a blank line starts a
  sentence (a list item does not - its lead-in still governs every item), and a short title line of a hard-wrapped
  text ends at its line end (not after an abbreviation such as «Cir.», not at a «X v. Y» running head). The passage
  shown stops at a heading: the one above the quoted words opens it, the next one is not shown and is no «next
  sentence». The cuts are used only when the file's pieces add up to the indexed text letter for letter. Order of
  part 2 only - no verdict, REPORT.md line or exit code changes.
- **A correct quotation that leaves out a footnote reference the page prints no longer reads OPERATOR or SCATTERED.**
  A court's PDF prints a small raised «3» after «statute.», a Policy Manual page «[1]», a GPO text «\1\»; a drafter
  leaves the reference out, as legal style does, and krokai read the missing digit as a changed word («the rule may be
  inverted») in about 98 % of sampled places on two law shelves. A Policy Manual sentence copied from the browser with
  its «[1]» glued to the word was accused too. Now `check` reads such a quotation a second time with the references the
  PAGE PROVES taken out - a PDF digit printed smaller, raised and glued (PyMuPDF's geometry), a `<sup>` / `<SU>` /
  `footnoteRef` / a link to a «#footnote» anchor, GPO's «\N\», a superscript digit, a «[N]» in a file that numbers its
  footnotes that way - and grades it PUNCTUATION: listed, naming each reference and «(footnote omitted)». A digit is
  never forgiven by its shape: the law's own glued numbers («RULES2», «AC21»), «within [90] days», a changed or dropped
  section, year or pincite stay loud, and the quotation pasted with the reference reads as before. The page label of
  the forgiven quotation is the verbatim one's.
- **A lead-in that ends its line with a dash no longer turns a correct quotation of the next paragraph into
  ALTERED.** Statutes end a lead-in with a dash and open the paragraph on the next line («is amended—» / «(1) by
  striking»; GPO's text prints the dash as «--», the U.S. Code's text and XML as one hyphen). krokai glued a hyphen at
  a line end to the next line («amended-(1)») but kept a space after GPO's «--», and a drafter either re-flows the
  break into a space («amended— (1)») or types it closed («amended—(1)») - whichever the source's spelling disagreed
  with read ALTERED or OPERATOR, «same letters, different word boundaries». On two law shelves (a real immigration
  matter's and one fetched from the publishers) the re-flowed copy read loud in 26 of 192 and 29 of 156 sampled
  sentences, the typed one in 146 of 192 and 96 of 156. A space between a dash and the punctuation mark after it no
  longer counts - removed on both sides, since a quotation has no line ends to tell the two apart - so the pasted, the
  re-flowed and the typed copy all read VERIFIED (190 of 192, 152 of 156; the rest were loud pasted too). In the
  word-boundary check a hyphen that does not stand between two letters or digits is a dash and parts two words, so
  a run-in heading typed «In general.—The Secretary» where the page breaks the line after the dash is no longer
  ALTERED; a hyphen inside a word («non-immigrant») stays inside its token as before, a word broken at a line end
  still joins, «pre- and post-» keeps its space, and a changed digit or an inserted «not» stays loud. The reading
  list's list-item rule follows: a lead-in's dash now reads «if-(1)», and that still opens the list (a range
  «(i)-(iii)» does not).
- **A Federal Register PDF that draws an accent as a mark of its own reads «fiancé(e)», not «fiance´(e)».** The
  Federal Register's PDFs print «é» as the letter «e» plus an acute accent glyph placed over it, and both PDF engines -
  and PDFium, the engine of Chrome's and Edge's PDF viewer - read the pair as «e´». On a shelf fetched from the
  publishers that was 54 acute accents in 8 Federal Register files («fiance´(e)», «naivete´», «Medellı´n» with a
  dotless i), 3 small tildes («Pen˜ a») and 2 graves («vis-a`-vis»), every one drawn over the letter before it. A
  correct quotation that writes «fiancé(e)» differs from «fiance» in a letter, and it read loud (ALTERED, PARTIAL,
  OPERATOR, NOT FOUND) in 41 of 41 sampled sentences. krokai now joins such a mark to its letter where PyMuPDF's glyph
  geometry proves it sits on it - poppler's rule (the extractor behind pdftotext) at half its tolerance, because a
  court opinion's font prints a comma as a cedilla glyph that poppler's tolerance would turn into «ķ» - and gives
  pypdf's text of the same page the same joins. A mark in a place of its own (an apostrophe drawn as «´», a backtick
  quotation mark, an OCR layer's tildes) is left as it was, and with PyMuPDF not installed nothing is joined. After, on
  the same sentences: «fiancé(e)» typed reads clean in 41 of 41 (31 VERIFIED), a digit or a word changed is never
  clean, and 263 control sentences on two shelves did not move. A quotation pasted from a PDF viewer still carries
  «fiance´(e)»: it is now read a second time with the accent composed and comes back PUNCTUATION, naming the mark; one
  that drops the accent («fiance(e)») now reads as it reads against every copy of the law that prints «fiancé(e)».
  Each PDF's text is extracted once more (extractor version 4).
- **A law page saved in windows-1252, as its publisher served it, reads with its no-break spaces and accented letters,
  not «�».** The Foreign Affairs Manual's pages (fam.state.gov) are HTML that declares `charset=iso-8859-1`, and
  krokai read every text file as UTF-8: each byte of such a page above ASCII became U+FFFD. On a shelf fetched from the
  publishers that was 6 058 no-break spaces and 3 «é» in 8 copies of three 9 FAM chapters; on a copy of a real
  matter's shelf, 386 in 9 FAM 302.8 and 33 more («§», «·», a soft hyphen) in three text files that declare no
  encoding at all. A correct quotation across a no-break space read PUNCTUATION in 20 of 20 sampled sentences on each
  shelf, and one holding the «é» read ALTERED - and nobody could see why, because a browser shows the page right. Now
  bytes that are valid UTF-8 read as UTF-8, exactly as before (each of the other 412 text files on the two shelves
  reads byte for byte the same, and a page whose meta still says iso-8859-1 over UTF-8 bytes reads as the UTF-8 it
  is); only the bytes that are not UTF-8 are read in the single-byte encoding the file declares - its XML declaration,
  or a `<meta>` charset in its first 1024 bytes - and in windows-1252 when it declares none. By the Encoding Standard
  «iso-8859-1», «latin1» and «ascii» are labels of windows-1252, so 0x92 is «’», not a control character. Those bytes
  are read one at a time, so a UTF-8 page with one stray windows-1252 byte keeps its UTF-8. After, on the same sampled
  sentences: the no-break-space quotations read VERIFIED in 40 of 40, printed and typed with a plain space, and so did
  the «é» ones (5 of 5); of 26 sentences with «§», «·» or a soft hyphen, 23 read VERIFIED (11 already did, from the
  PDF copy of the same memo), 1 TYPESETTING (was ALTERED) and 2 keep the TRUNCATED_OPENING they had; no clean verdict
  became loud, and a digit or a word changed in them is never clean. `fetch` still stores the bytes the publisher
  sent, unchanged.

- **A correct quotation of GPO's text or of a Federal Register PDF, typed with ordinary quotation marks and dashes,
  verifies.** GPO's text files print a double quotation as two backticks and two apostrophes (a quotation inside it
  as one backtick and one apostrophe) and an em dash as «--»; a Federal Register PDF prints a double quotation as two
  single curly marks. Measured on two law shelves (a copy of a real matter's, and 437 files fetched from their
  publishers), thousands of sentences each: such a quotation typed the ordinary way read PUNCTUATION («the punctuation
  drifted») 15-19 times in 20 sampled sentences per class - and so did a VERBATIM copy of a GPO sentence (18 of 20),
  because the quotation lost every backtick while the corpus kept them. The same demotion hit a plain hyphen, «/» or
  inch mark where a page prints U+2010 / U+2011 / U+2015, U+2044 or U+2033, and an invisible U+2060 WORD JOINER; a
  quotation pasted with U+02BC (the apostrophe of the Ukrainian keyboard layouts) read PARTIAL / ALTERED / OPERATOR -
  24 of 24. The normaliser now folds these on both sides of every comparison (CLDR's Latin-ASCII targets; letters and
  digits unchanged); GPO's «--» is folded after the line-end rule, so a lead-in's line break («is amended--» / «(1)
  by striking …») stays a space. A backtick comes off a quotation only as a code span's delimiter - CommonMark's rule
  alone would read GPO's two quoted terms in one sentence as code. A look-alike that is still reported is named by its
  code point in the PUNCTUATION detail («(U+201F DOUBLE HIGH-REVERSED-9 QUOTATION MARK)»). After, on the same sampled
  sentences: 135 of 156 GPO / Federal Register quotations typed the ordinary way read VERIFIED (1 before; 15 now get
  the exact match's WRONG_SPEAKER advisory, 6 keep TRUNCATED_OPENING); the look-alike classes and the U+02BC pastes
  verify; no clean verdict became loud, and a digit or a word changed beside a folded mark is never clean. Left as
  the source prints them, each for a reason: «×» (typed as the letter «x»), «›» (a breadcrumb), a PDF's detached «´»
  (a missing letter, not a mark), U+FFFD (a decoding defect).

- **`check-exhibits` reads the exhibit lists and list mentions it still left half-read.** Measured on a copy of a
  real matter, four shapes:
  - A list that opens with a range: «(Exhibits Y89–Y99, Y102)» read the range and stopped there, so Y-102's file
    read «not cited».
  - A list after the word continues its series. «Exhibits Z1, Z2, Z3» read Z-1 only when Z is not a series of the
    package. «Exhibits J-1, J-2» dropped J-2 as a visa code.
  - A list that prints each id alone on its line: «Exhibit Y12», or the same line with a Markdown hard break. It was
    read in part, so «CITED IN A SENTENCE, NOT IN THE EXHIBIT LIST» named hundreds of ids that the list does name.
  - A partial list, such as an enclosure list of five, made «FILE NOT IN THE EXHIBIT LIST» list nearly the whole
    package again.

  Now:
  - A range counts as a list item.
  - An id that continues a list the word opened, in the same letter as the item before it, is read. Another letter
    still needs the bare-token rule, so «Exhibit B-3, H-2 status» keeps H-2 a visa class.
  - A run of three or more lines that print only «Exhibit <id>» is a list. A heading over its own paragraph is not.
  - A list that names under half of the package's ids keeps its count in that section and says why it names no ids.
  - `facts` blanks every id the reader takes, so «Exhibits Y42, Y43» no longer leaves «43» as a fact digit.

  On the copy, the filed petition's report and the 179 drafts' report are byte-identical before and after.
- **`doctor` no longer says RapidOCR «installed» when OCR cannot run.** rapidocr loads its engine only when the
  first page is read (since rapidocr 2.0.6 onnxruntime is no longer its dependency, yet still its default engine),
  so `doctor` - which only imported `rapidocr` - said «installed» with no onnxruntime, with an onnxruntime that does
  not load, and with no PyMuPDF to render pages. Then a broken-font PDF (Type 3 with no Unicode map) stayed a
  cipher: a true quotation from it came back NOT FOUND, its line pointed to `krokai fix-pdf`, and `fix-pdf` ended
  in a traceback. `doctor` now loads what a repair loads, says «installed, but OCR cannot run» on a half install,
  names each missing or failing piece and prints one command that completes OCR for this install (`<python> -m pip
  install …`, `pipx inject krokai …`, or for uv `uv tool install "krokai[all]" --with rapidocr --with onnxruntime`;
  the uv form of the extras command now keeps OCR that is there, since a uv re-install drops what it does not name).
  The repair refuses before it renders a page, in one line with that command; `check` and `quote` print it once per
  file instead of «Type 3 repair FAILED» twice; `fix-pdf` and `fix-pdfs` print one line and exit 1. OCR stays out
  of `krokai[all]`.
- **`doctor` no longer says READY on an install that cannot download law or read a .docx or a PDF.** A bare
  `pip install krokai` - the command PyPI's page shows first - passed `doctor` with `STATUS: READY`, and then
  `fetch` stopped («`requests` is not installed»), `check` marked every .docx draft NOT READ, and a quotation
  from a PDF source came back NOT FOUND because the PDF was never read. `doctor` now lists `requests` among the
  optional libraries, names under the table what each missing one stops, prints one command that adds them to
  the Python this krokai runs on - `python -m pip install "krokai[all]==<version>"` for a pip install, `pipx
  inject krokai …` for pipx, `uv tool install "krokai[all]"` for a uv tool, the bare packages for a clone or a
  copied folder - and ends `STATUS: LIMITED` (exit 0: a locked-down machine may never be allowed to install
  them). `fetch`, `fetch-precedent`, `doctor --probe-sites` and the "never read" lines for a PDF or a Word file
  print the same command; the old `pip install <name>` named the pip first on PATH. A full install sees one new
  row, `requests installed`. INSTALL.md and INSTALL-FOR-AI.md also said a missing `mammoth` leaves .docx «read
  through the raw-XML pass only» - such a file is never read - and never named `requests`.
- **A real U.S. government site is no longer refused as a «lookalike».** `fetch` refused every host that wears
  the label `gov` and is not on a pack's list, «before any request» and with «There is no flag for this one»: cdc.gov
  (the I-693 Technical Instructions), ice.gov (SEVP guidance), whitehouse.gov, archives.gov, nsf.gov, bis.gov - and,
  in a matter with the default pack alone, uscis.gov and justice.gov too - while the setting that does accept them
  (`grounding.primary` in casefile.json) went unnamed. Measured on a 556-URL law list: 29 URLs refused with both U.S.
  packs, 316 with the default pack. A name that ENDS in `.gov` or `.mil` is now never a lookalike - only a verified
  U.S. government body can register one (CISA manages .gov, the DoD .mil) - and every U.S. pack declares the `gov`
  zone (`us-federal` also `mil`), so those hosts are OFFICIAL: none of the list's real .gov / .mil URLs is refused.
  The detector still refuses what it exists for - `uscis.gov.ru`, `uscisdhs-gov.us`, `uscis.com`, and the
  `uscis-govdhs.us` link a model gave in that list - and its refusal now names the test that fired (an official
  label outside the U.S. zones, or an agency's name on someone else's site) and, on purpose, no setting. A .gov host
  that no pack of the matter takes is STOPPED, not refused, with every setting that takes it named.
- **The OCR advice names the language and the mode that reads a labelled page.** Every place that tells you to
  OCR pages - the picture pages (`library`, REPORT.md, `sidecar`) and the files with no text layer (the build
  output, REPORT.md, `sidecar`, `facts add`) - said «OCR those pages» or «OCRmyPDF --redo-ocr» and named no
  language, while OCRmyPDF and Tesseract read English unless told. Measured on a copy of a real matter: a Russian
  picture under an English label, re-OCRed as advised, came back with 0 of its 497 words - and, now an OCR page,
  it was no longer named as a picture page, so the warning went away while the quotation stayed NOT FOUND. The
  advice now reads «ocrmypdf -l eng+rus --redo-ocr in.pdf out.pdf» - every language the pages show, English and
  Russian in the example - and names ABBYY FineReader's PDF recognition mode «Use OCR» with the same OCR
  languages. Each OCRmyPDF command was run on copies of real pages before it was written: with the languages
  the page's three quotations VERIFIED; a plain run stopped at a page carrying a typeset label («page already
  has text»), `--skip-text` passed it over, `--redo-ocr` kept the label and lost no word of a file's typeset
  pages, and `--force-ocr` turned those pages into an OCR reading of themselves. ABBYY's setting is named from
  its own guide and was not run here.
- **A citation to a Policy Manual part past L is an address.** The `us-immigration` pack read a part letter A-L
  only, while the live manual runs past L in four volumes (each volume's own page on uscis.gov, 2026-12-04): volume 2
  parts M-Q (O, P, R, TN and K / V nonimmigrants), volume 7 parts M-R (asylee adjustment, legalization, registration,
  other programs, rescission, abandonment), volume 8 parts M-Q (aliens unlawfully present, previously removed …) and
  volume 9 parts M-S (… consent to reapply). A quotation cited to «8 USCIS-PM O.6» or «Vol. 7, Pt. M, Ch. 2» got no
  address at all: no «not in your sources folder - download it», no MATCHED, no FOUND_ELSEWHERE - and a quotation
  under «7 USCIS-PM M.2» beside that very chapter read «no citation nearby». `krokai intake --address "8 USCIS-PM
  O.6"` refused the downloaded chapter as NO ADDRESS, and a page of such a part whose official title carries a listed
  word could not be indexed by that title. Every part-letter class of the pack now reads ANY letter, so a part USCIS
  adds later - or one a model invents - still gets an address and «download it» rather than silence. Measured on five
  live chapter pages past L, each saved as HTML and as a select-all copy: every file binds exactly its own chapter;
  the whole chain on a scratch matter (check -> «download it» -> intake -> check) ends VERIFIED and MATCHED. On a copy
  of a real law shelf the law text's own cross-references gain 27 real citations (7.Q.2, 7.O.5, 2.M.4 …) and no
  prose, no file binding changes; six filed papers of the same matter cite no part past L, so no row of theirs moves.
  The prose stays prose: «part of», a Roman «Part II», «Pt. 3», a time («5 pm on 3 December») and a part-level cite
  with no chapter give no address.
- **A Policy Manual chapter saved from uscis.gov is checked even when its official title says «Analysis» or
  «Review».** krokai leaves a file out of the corpus when its NAME carries a word of our own working files
  (analysis, review, notes, summary …), so that our notes about the law are never graded as the law. The manual
  titles 8 of its 459 chapters with such a word - among them the three an adjustment petition argues discretion
  from: 1.E.8 «Discretionary Analysis», 7.A.10 «Legal Analysis and Use of Discretion» and 7.A.6 «Adjudicative
  Review». Saved under its official name, such a chapter was left out, and a quotation of it read «on disk but
  EXCLUDED» unless the user found `keep_sources`: on a copy of a real law shelf 9 official copies were left out,
  and 7.A.6 had no checked copy at all. A file the name rule would leave out is now indexed when every listed word
  of its name stands in the official title its own page prints - a uscis.gov page's breadcrumb followed by the same
  heading, or its «Chapter C - <title> | USCIS» title with the breadcrumb (Save As, a select-all copy, Print to
  PDF, a web clipper) - and the corpus build, REPORT.md («Indexed although the name rule would leave them out») and
  result.json (`corpus_titled`) list each such file with the title and the chapter. A title line, a short form or a
  «source:» link is not enough: a note or a summary of a chapter carries exactly those (in that matter's own
  research folders, five of our reports and reviews named a chapter that way, and none carried the page's layout).
  Our own writing about a chapter stays out and stays named, and so does the page itself under a name with a word
  of our own («…-notes»), or a short section copied out of it. Measured: on the shelf copy 7 of the 9 official
  copies are back in (the other two are 1-2 KB section snapshots with no page layout); of the matter's 540 own
  files whose names carry a listed word, the 9 let in are copies of official pages, none our writing.
- **A Policy Manual page saved from uscis.gov is no longer every chapter its menu lists.** To check a quotation
  cited as «7 USCIS-PM A.6», krokai asks which files on disk ARE that chapter, and the answer came from the first
  8 000 characters of each file: «volume 7» and «chapter 6» anywhere there. A page saved from the USCIS site prints
  the manual's whole table of contents in exactly that place - every volume, the parts of the volume on show, the
  chapters of the part on show - so one saved chapter counted as almost every chapter: on a copy of a real law
  shelf, 37 163 of 37 209 (file, chapter) pairs named a chapter the file is not. A quotation of a chapter that was
  never downloaded then read «the cited source IS on disk and these words are not in it» - the shape a fabrication
  makes - instead of «not in your sources folder, download it», and words of one chapter cited under another
  chapter's address (part A for part B) could read as a match. A file now counts as a chapter only when it names
  ITSELF that chapter: its file name (`7-USCIS-PM-A.6`, `vol7-partA-ch06-…`, `volume-7-part-a-chapter-6`), its own
  uscis.gov address labelled as its source (a web clipper's `source:`, a browser's «saved from»), the address as its
  title line, or the page's breadcrumb followed by the heading that repeats it - which is how the site prints a
  chapter whether it is saved as HTML, copied with select-all or printed to PDF. A link to another chapter, a
  footnote citing it and a policy alert amending it are mentions, not identity. On the same shelf: 58 of 58 pairs
  are the file's own chapter, none foreign, none missed; policy alerts and chapter pages fetched from the live site
  bind exactly what they are. A chapter left out of the corpus for a word of its own file name is now named by that
  name, as on disk, when its address is cited.
- **`krokai selftest` prints its list of failures again when a check's note is not text.** A failing check whose
  note was a tuple crashed the summary line (TypeError, exit 1) before any failure was listed.
- **A citation's distance from a quotation is counted in the characters the page shows.** The citation that
  names a quotation's source is the one within 140 characters of it, and a miss is classified by the citations
  within 400 - but a Markdown draft spends characters a reader never sees: a letter exported to Markdown by
  Google Docs puts a backslash before hyphens, periods and ampersands, and its bold and italics are asterisks. So
  one letter saved as .docx and as .md could give a quotation two different sources. Both distances are now
  counted on the rendered page, and so are the short quoted phrases and cited paragraphs listed as not examined;
  a Word draft or a plain text reads exactly as before.
- **A Markdown draft's citations are read the way its page shows them.** A case name in italics -
  `*Alpha v. Gamma*, 701 F.3d 101` - was no full citation, so a quotation beside it was checked against no
  address; and a letter exported to Markdown by Google Docs writes `26 I\&N Dec. 884`, which named no decision
  at all. The citation finder now reads what a reader of the rendered page sees: emphasis and backslash escapes
  come off, code spans and web addresses stay as written. Only the finder changed - a quotation is compared
  exactly as before, and a Word draft or a plain text reads as before.
- **The Policy Manual's long form is read as its address.** «USCIS Policy Manual, Vol. 6, Pt. F, Ch. 5»,
  «Policy Manual, Volume 6, Part F, Chapter 5», «(Vol. 6, Pt. F, Ch. 5)» and USCIS's own
  «Volume 1 > Part E > Chapter 6» now name the same chapter as «6 USCIS-PM F.5». They used to name nothing: a quotation
  attributed to the chapter was addressed to the decision cited in the next sentence, and a filed letter read
  «not checked: … is not in your sources folder. Download it» while the chapter sat on disk without those
  words. Such a quotation is now NOT_FOUND against the chapter it cites, and a source cited beside it that
  is not on disk is still named, with the download advice. A limit that was always there for every citation
  form, and now reaches this one too: a citation that opens the next paragraph - the next entry of an exhibit
  list, say - can be taken for the address of a quotation just before it.
- **«26 I&N Dec. at 890» no longer sends you to download a decision that does not exist.** The number after
  «at» is a page inside a decision, not the page it starts on, and it was read as decision 26/890. The short
  form is still a legal citation; a miss cited only by such a form (or by a bare «§ N» or a reporter cite
  alone) now says it names no document, instead of «not in the corpus at all».
- **A case against USCIS is no longer a citation by accident.** «Acme Institute v. USCIS»
  with no reporter counted as a legal citation because the «U.S.C.» test matched the letters inside
  «USCIS»; a case name alone is no citation, as for every other party. «8 U.S.C. § 1255» and «8 USC 1255»
  are unchanged.
- **A district court docket completes a case citation.** «Doe v. Mayorkas, No. 2:26-cv-01234-ABC», «No.
  26-cv-04321» and «3:26CV0001-XYZ» bind the case as an address, as a reporter cite or an appeals docket
  («No. 24-4790») already did.
- **A lost law register no longer makes an older edition current.** A matter copied, zipped or synced
  without its `.krokai/` folder, a register emptied to `{}`, or one krokai 0.26.0 rewrote with no chain
  read every older edition as current law: a quotation of it came back VERIFIED while `law/INDEX.md`
  beside it still marked the row `🔴 SUPERSEDED`. An older edition the index marks and the register does
  not name is now graded SUPERSEDED_EDITION, so `check --strict` exits 1 where it exited 0, and `check`
  names the provision with the repair: copy the register back from the matter this one came from.
  Until then `intake` still refuses a newer edition of that provision, as before. A register that
  names a file still decides it, so a valid register changes no verdict.
- **`intake` puts a deleted current edition back.** If the current edition's file was deleted from the
  library and the same bytes are fetched again, they are restored under the registered name (status
  RESTORED). They used to be removed from the inbox as ALREADY HAVE, so no copy of the law in force was
  left, and its quotations read ALTERED against the older edition.
- **`close` reads the law register even when the bank is empty.** A register that `check` stops on is
  now `[6] … the law register cannot be read 🔴`, exit 1. It used to be ALL CLEAR, exit 0.
- **A filed draft saved as `.docm`, `.dotx` or `.dotm` is checked.** Word's macro-enabled document and
  its two template formats are the same kind of file as a `.docx`, but `check` walked past them: no
  line named the file, `check --strict` exited 0 and `close` said ALL CLEAR over a document whose
  quotations were never read. They are now read like a `.docx` (on an install without `mammoth`: NOT
  READ with the install line, `--strict` exit 3). `intake` reads such a file as a Word document too,
  where it used to read its ZIP bytes as text.
- **A UTF-16 text draft is read.** Windows PowerShell 5.1 writes `>` and `Out-File` as UTF-16, and so do
  Notepad and Word when «Unicode» is chosen: a quotation in curly marks in such a `.txt` or `.md` read
  «0 distinct quotations», exit 0. Text files with a UTF-16 byte-order mark - law texts too - are now
  decoded by it. A text draft holding NUL bytes (a save cut short, a binary file given a text name, UTF-16
  with no byte-order mark) is NOT READ with that reason, so `check --strict` exits 3 where it exited 0.
  An empty draft is still «0 quotations examined».
- **A draft `check` cannot read keeps its markers.** A draft that was NOT READ was also reported as
  «file gone - it carried N open markers», and its record of open `[MISSING: …]` / `[CONFLICT: …]`
  markers was erased; a marker written over before the next run that could read the file was then
  never named, and `close` said ALL CLEAR. The record is now kept until the file is read again, and
  `check` names a marker written over in the meantime. A deleted draft is still «file gone».
- **The legal appendix no longer presents words that are not the authority's own as verified.**
  `appendix` printed a dissent's words, and a commenter's words a rule's preamble recites, as «Verified:
  WRONG SPEAKER», with the note meant for the drafter («check that our text says …») inside the appendix
  the filing carries; a decision's headnote - the summary added when the decision was published - came out
  as «Verified: VERIFIED». Such an entry is now listed in its own excluded section, «Not the authority's
  own words», which says whose words they are (a separate opinion, the headnote, a recital in the source)
  and never prints «Verified»; `appendix --strict` exits 1 on it where it exited 0. The zone is asked
  again at every build, like the verdict. An entry quoting the opinion's own words is listed as before.
- **`bank add` says whose words a slice of a decision holds.** It prints the zone line `quote` prints
  (the opinion, the headnote only, a separate opinion), keeps it in the entry, and weights the entry 🟡
  when the words are not the authority's own: a headnote slice used to be banked 🟢 with no word about it.
  `check` and its exit code do not change: a dissent or a commenter that the draft quotes and attributes
  does not make `check --strict` fail.
- **A court opinion cited by party names is now an address.** A full citation - the party names and a
  reporter cite, a docket number or a Westlaw cite («Kamalthas v. INS, 251 F.3d 1279, 1284 (9th Cir.
  2001)») - now binds the quotation beside it to that opinion's file. The Ninth Circuit's own example of a
  misattributed quotation (a sentence of *Shrestha v. Holder* cited to *Kamalthas*) read `typesetting`
  with no address; with both opinions on disk it now reads `found elsewhere` - found in Shrestha's file,
  the address pointing at Kamalthas - and `check --strict` exits 1 where it exited 0. With only the cited
  opinion on disk the miss says «the source IS on this disk», no longer «not in the corpus at all». A case
  name standing alone in a sentence binds nothing, and a short form («Kamalthas, 251 F.3d at 1284», «Id.»)
  is still no address.
- **A decision that cites another is no longer taken for it.** A file is a decision when it names itself so
  - its file name, its own caption («KAMALTHAS, PETITIONER», «Matter of CHAWATHE, Applicant»), EOIR's «Cite
  as 25 I&N Dec. 369» running head or a title line at its very top - never because its text mentions the
  decision. A BIA decision's sentence cited to a decision it cites read `verified` with the address
  matched; it now reads `found elsewhere`. `bank add` refuses the citing decision's file under the cited
  decision's address, where it used to accept it.

### Upgrading from 0.28.0

Measured on Windows on throwaway installs of 0.28.0 from PyPI, with pipx 1.19.2 and uv 0.13.10:

- Installed with pip: run `python -m krokai upgrade` (or `pip install -U krokai`). `krokai upgrade` run
  through the install's `krokai.exe` stops before pip, changes nothing and prints that command - with
  Windows' TEMP folder on the install's drive and on another drive; nothing is left half-installed.
- Installed with pipx or uv: `krokai upgrade` runs `pipx upgrade krokai` / `uv tool upgrade krokai`, and
  the install is 0.29.0 afterwards. The `krokai.exe` it was started from cannot be replaced while it
  runs, so pipx warns that the file «does not match» and uv prints «Failed to install entrypoint»; that
  old `krokai.exe` keeps working and starts 0.29.0. You can also run `pipx upgrade krokai` or `uv tool
  upgrade krokai` yourself. A uv install pinned to a version (`uv tool install krokai==0.28.0`) stays on
  it, as uv's hint says; `uv tool install krokai@latest` takes the new release.
- The assistant block 0.28.0 wrote into a matter's CLAUDE.md is the one 0.29.0 writes: nothing to refresh.
- After the update a bare install (`pip install krokai`, no extras) ends `doctor` with `STATUS: LIMITED`
  and the one command that adds the missing readers: that is the new check speaking, not a failed update.
- An installed 0.28.0 states this release by itself once it has been 24 hours on PyPI (one check a day at
  most; off with `KROKAI_UPDATE_CHECK=0`).

## [0.28.0] - 2026-11-30

From this release on, an installed krokai says itself when PyPI has a newer release, or has withdrawn
the installed one, and `krokai upgrade` updates a pip, pipx or uv tool install. Nothing that grades a
quotation changed since 0.27.0: no reader, extractor or checker was touched, so a round 0.27.0 graded
stands. On Windows the way to take this release matters - read «Upgrading from 0.27.0» first.

### Added

- An installed krokai learns of a new release. At most once a day one anonymous GET of
  `https://pypi.org/simple/krokai/`; a release is announced only after 24 hours on PyPI, a withdrawn
  (yanked) installed version at once. Facts only: one stderr line after a command (once a day per
  version, never stdout), a line in the SessionStart hook's context plus one `systemMessage` line (the
  hook reads the cache, never the network), and `doctor`. Off with `KROKAI_UPDATE_CHECK=0`,
  `NO_UPDATE_NOTIFIER`, `DO_NOT_TRACK=1`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`; off in CI and
  under `selftest`. It never updates anything.
- REPORT.md names the krokai version that graded the round.
- `doctor` names an assistant block that differs from the one this version writes.

### Changed

- `krokai upgrade` updates a pipx or uv tool install through `pipx upgrade` / `uv tool upgrade`
  (their venvs have no pip), refreshes the matter's assistant block beside its hooks, reads the new
  version back from a fresh process (`now installed:`), names a uv version pin (`uv tool install
  krokai@latest`) and a launcher uv could not replace, and asks to re-run `check`.

### Fixed

- On Windows, `krokai upgrade` run through a pip install's `krokai.exe` made pip fail on the running
  launcher and left the install broken («No module named 'krokai'»). It now stops before pip and
  prints `python -m krokai upgrade`.
- `krokai init . --claude-md-only` in an existing matter no longer prints «Nothing was touched»
  before refreshing the block.

### Upgrading from 0.27.0

Measured on Windows on throwaway installs of 0.27.0 from PyPI, with pipx 1.19.2 and uv 0.13.10:

- Installed with pip: run `python -m krokai upgrade` (or `pip install -U krokai` from a terminal) -
  NOT `krokai upgrade`. 0.27.0's `upgrade` run through the install's `krokai.exe` leaves the install
  broken: pip cannot replace the running `krokai.exe` (WinError 32) and the next command says «No
  module named krokai». It broke with Windows' TEMP folder on the install's drive and on another
  drive. To repair such an install, run `python -m pip install -U krokai` with that install's Python;
  pip then warns about the folders `~rokai` and `~rokai-0.27.0.dist-info` it left in `site-packages`
  until they are deleted. From 0.28.0 on, `krokai upgrade` stops before pip in this case and prints
  the `python -m krokai upgrade` command.
- Installed with pipx or uv: run `pipx upgrade krokai` or `uv tool upgrade krokai`. 0.27.0's own
  `krokai upgrade` stops there with «No module named pip» and changes nothing. A uv install pinned to
  a version (`uv tool install krokai==0.27.0`) stays on it after `uv tool upgrade`, as uv's hint says;
  `uv tool install krokai@latest` takes the new release.
- The assistant block 0.27.0 wrote into a matter's CLAUDE.md is the one 0.28.0 writes: nothing to
  refresh this time.

## [0.27.0] - 2026-11-29

Five changes fix answers 0.26.0 gets wrong on a real law shelf or a real draft: a model's summary
saved under a decision's name was indexed as the decision; a correct quotation of a passage whose
source stores a ligature («fi») as one character did not verify; a long quotation after a short
quoted term in the same paragraph was never examined; a damaged law register read as empty, and the
next `intake` wrote over the edition history; a filed .docx that `check` could not read passed
`check --strict`. The rest are new surfaces - a reading list, the printed page and the zone of a
match, a fact bank, the exhibit list - each measured on a copy of a real matter before it shipped.

### Added

- `check` writes `READING-LIST.md` beside `REPORT.md` on every run: each quotation of the filed
  documents with the draft sentence that uses it and the passage of the source around it (the quoted
  words in bold, words left out in italics). Flagged quotations come first, in REPORT.md's order; the
  rest are ordered by plain facts - an OCR text layer, another speaker, «may» against «must», a
  limiter next to the words, words left out, no citation beside it, numbers. A clean quotation
  carries no «passed» label: whether verbatim words support the sentence is a question of reading. In
  a sentence that is a list, a limiter is named only from the list's opening words, the quoted item
  and what follows the last item, never from a neighbouring item; a list longer than the passage
  shown is read whole.
- `check --judge <channel>`, off unless asked for: a model on an HTTP channel from `channels.json`
  reads each clean filed quotation against its passage, and the ones it doubts go first in part 2 of
  `READING-LIST.md`. That order is all it changes - never a verdict, a `REPORT.md` line, the exit
  code or a label beside a quotation. Every request goes through `gate` with the matter's surnames
  first; a missing key or a failing model leaves the plain order.
- `quote`, `check` and `READING-LIST.md` name the page the source prints beside the PDF page: «PDF
  page 4 of 12, printed page 299»; a GPO Federal Register or Statutes at Large text by its own page
  markers («printed pages 41300-41301»); «printed page unknown» and why, where the file proves
  nothing. `result.json` rows carry `page.printed`.
- In an I&N Dec. decision they also name the part the words stand in: «zone: the opinion», «zone: the
  headnote only, not the opinion», «zone: a separate opinion only - «DISSENTING OPINION: ...»» (a
  dissent's words are also WRONG_SPEAKER, however far below its heading), or «zone unknown» and why.
  `result.json` rows carry `zone`.
- A fact bank. `facts add --exhibit <id> --from ... --to ...` slices a passage out of the exhibit
  file whose name carries the id, the way `bank add` slices a quotation (a dry run unless `--apply`);
  `krokai facts` lists it (`facts/FACT-BANK.md`). `check` holds each draft sentence that cites
  `[F-nnn]` to its slice: SUPPORTED, NOT_IN_SLICE (a date, an amount or a number the slice lacks),
  WRONG_EXHIBIT, SLICE_GONE, UNKNOWN_ENTRY, NOTHING_TO_HOLD - names and OCR slices are advisories. A
  red one in tiers A+B counts toward `check --strict`'s exit 1.
- `check-exhibits` reads the exhibit LIST a petition prints - a table column headed Exhibit / Ex. /
  No., or lines «Exhibit K28 - ...» - apart from its sentences, and reports what is listed but never
  cited, cited but not listed, and filed but not listed (advisory sections). Aliases («X-13 (=
  P-07)») answer for each other; ranges («B-1 through B-5», «(K60-K66)») cite their middle.
- A PDF page whose words are in a picture under a short typeset label - fewer than 50 characters in
  the page body over a picture covering a tenth of the page or more, or 50 or more drawn paths, and
  no OCR reading - is named: in the build output, REPORT.md (a section, and a note under NOT FOUND),
  `result.json` `picture_pages`, `quote`'s NOT FOUND ladder, `library` and `sidecar`.
- A quotation split in two pieces that stand side by side in the source is graded as one: a
  TRUNCATED_CONDITION or TRUNCATED_OPENING row whose missing words another piece within 300
  characters quotes (no blank line between) is graded again joined, and the row says so («split
  quotation - read together with ...», `result.json` `split`, REPORT.md «Split quotations read
  together»). A place where the piece stands alone keeps its alarm.
- `not_examined` has a bucket `unpaired`: a quotation mark with no partner, listed per file and in
  REPORT.md with the cure; never the exit code.
- A Simplified Chinese README (`README.zh-CN.md`) and `CITATION.cff` («Cite this repository» on
  GitHub). The package summary and keywords on PyPI are new with this version.

### Changed

- Which files in a sources folder are primary sources. The name rule for derived files (analysis,
  summary, notes, memo, brief, review, draft, report, ...) matches only a whole word of the file
  name: «memo» no longer inside «memorandum», «notes» inside «footnotes», «report» inside «reporter»,
  «our-» inside «Hosseinpour-». A file whose name cites an I&N decision and whose head prints none of
  a decision's caption lines («Decided ... <year>», «In ... Proceedings», a counsel, charge or panel
  line) is left out - on a real shelf, a model's summary saved under a decision's name verified
  quotations as the decision. `keep_sources` in casefile.json (names or globs) keeps a primary source
  a rule caught. The build output, REPORT.md and `result.json` (`corpus_derived_why`, `corpus_kept`)
  give each left-out file its reason.
- `check-exhibits` reads the exhibit ids of any series a package declares (a folder «Exhibit Y», or
  two or more numbered names), the token right after «Exhibit», «Ex.» or «Exh.» whatever its letter,
  a Cyrillic or Greek look-alike letter (read and named), «V-67-1» as part 1 of V-67, and «Exhibit
  O2» with no dash after the word (a bare token still needs one, and «K1-K102» starts a range). A .md
  document is read as CommonMark renders it, list lines that escape their dash and list continuations
  («Exhibits Y42, Y43») included. `facts add --exhibit` takes the same ids.

### Fixed

- A PDF that stores a ligature as one character (U+FB00-FB06: ff, fi, fl, ffi, ffl and the two st -
  the «fi» of «certified») is compared with the letters spelled out, on both sides of every
  comparison and in the page, page-marker and zone tables. Before, a correct quotation of such a
  passage could grade PARTIAL, ALTERED, OPERATOR or FRAGMENTS. It is not NFKC: «³», «½», «™» stay as
  they are.
  A page-count file written by an earlier version is measured again once.
- Quotation marks are paired before the length filter, by their neighbours: a long quotation after a
  short quoted term in the same paragraph is examined. Before, the pairing restarted at the short
  term's closing mark, so the long quotation was skipped and the prose after it could be examined as
  a quotation. A straight mark its neighbours cannot decide closes a waiting quotation, else opens
  one; after «(», «[» or a dash it opens, before «)» or «]» it closes; «„...“» pairs. Every quotation
  0.26.0 examined is examined again - measured on 63 inputs of legal typography, none lost.
- A CORRUPT law register (`.krokai/law_registry.json` with a merge-conflict marker, invalid JSON or
  UTF-8, cut short, or of the wrong shape) stops the commands that grade or file law, with exit 2 and
  a message that names the file, the reason and the repair; `close` and the Stop hook say so. Before,
  it read as empty: every older edition verified as current, and the next `intake` wrote a fresh
  register over the history. A register that begins with a UTF-8 BOM is now read. A MISSING register
  still reads as a fresh matter.
- The register stores its paths relative to the matter, so a moved or copied matter keeps its edition
  history (a register 0.26.0 wrote, with absolute paths, is read too); and `intake` never writes over
  a law file - a missing current file, a `__revN` name already taken, or another file under the name
  is REFUSED, the same bytes are registered, and the sha256 is taken from the bytes on disk.
- A filed .docx or .doc that `check` cannot read - damaged, a password-protected Word file, plain text
  named .docx, empty, without a Word part or without text, or mammoth not installed (the install line
  is printed) - is NOT READ with its reason on every surface: the per-file line, the summary, REPORT.md
  above the verdicts, `result.json` `unread`, `READING-LIST.md`. `check --strict` exits 3 when one is
  in tiers A+B, and `close` names it and does not clear. Before, it read as «0 quotations examined» and
  `--strict` passed. A .pdf, .rtf or .odt in tiers A+B is named 🟡 - a format `check` does not read -
  never the exit code. Not every document yet: a filed .docm, an empty .md or .txt, and `close`'s view
  of a 🟡 file are still open.
- The Statutes at Large page marker of a GPO text (`[[Page 110 STAT. 3009-547]]`) is stripped like
  the other page markers: a quotation across one was NOT_FOUND.
- In an I&N Dec. decision, the word «dissent» near the majority's text no longer makes it
  WRONG_SPEAKER.

### The exit code of `check`

| exit | what it means |
|---|---|
| `0` | the run finished. Without `--strict` this is the code whatever the report holds - read REPORT.md |
| `1` | `--strict`: something in tiers A+B needs a human (the summary's «needs a human in tiers A+B»). Also: no matter here - no casefile.json in this folder or above it |
| `2` | nothing was graded: the corpus is empty, or the law register exists and cannot be read |
| `3` | `--strict`: a document in tiers A+B could not be read, so nothing in it was checked |
| `4` | `--strict`: quotations in tiers A+B name sources you have not downloaded («NOT CHECKED») |
| `5` | `--strict-address`: a quotation in tiers A+B has no address that can be checked |

When several hold, 2 stops the run before any verdict; `--strict` returns the first of 1, 3 and 4;
`--strict-address` returns 5 only when none of those did.

### Upgrading

- Installed with pipx or uv tool? Update with `pipx upgrade krokai` or `uv tool upgrade krokai`.
  0.26.0's `krokai upgrade` calls the environment's own pip, and those environments have none.
- After the update, refresh the assistant block in each matter: `krokai init . --claude-md-only` from
  the matter folder. `upgrade` refreshes the hooks, not this block, and the block now says how to read
  a printed page and a decision's headnote, and its NOT FOUND ladder names a picture page.
- Going back to 0.26.0 after 0.27.0 has written a matter's law register: run krokai from the matter
  folder itself, the one that holds casefile.json. 0.26.0 reads the register's paths against the
  folder it runs in, so from a subfolder of the matter, or from another folder with `--dir`, every
  older edition reads VERIFIED instead of SUPERSEDED_EDITION (measured on a synthetic matter through
  0.26.0's own corpus and check functions). Back on 0.27.0 the register reads right from anywhere,
  including entries 0.26.0 wrote in between.

## [0.26.0] - 2026-11-26

Three changes, each found by measuring krokai on a copy of a real matter (a filed petition with 129
quotations, and the exhibits filed with it) and each measured before it shipped. A match in a PDF
did not say which page of the file it stands on. A short typeset PDF was set aside as a scan. And a
quotation cut so that it drops the condition it hangs on («...is considered to be in status during
that vacation» without «, if the student has completed ...») read VERIFIED.

### Added

- `quote` and `check` name the page of a PDF a quotation stands on: «PDF page 3 of 12», «PDF pages
  3-4 of 12» across a page break, «(also on page 9)» when the file repeats the words. `result.json`
  rows carry `page`, and REPORT.md prints it beside «Found in». The number is the page index in the
  PDF file, not the printed page a citation names. When the page cannot be told safely the line says
  «page unknown» and why - the per-page counts are checked against the indexed text first.
- The text cache keeps per-page counts beside each PDF's text (`*.pages.json`); a cache written by an
  earlier version gets them on first need.

### Changed

- A PDF under the 200-character text floor is indexed - with the «SHORT text source» warning a short
  text file already gets - when it reads as a typeset document: a typeset text layer, no picture
  covering a tenth of a page or more, and a line of text in the page body. Before, every PDF under
  the floor was set aside as a scan to OCR. A label or a stamp over a picture, a label alone in the
  page margin, an OCR layer that thin and an empty page stay out, and the build output and REPORT.md
  now say why, file by file. The page geometry needs PyMuPDF (`krokai[all]`); without it a short PDF
  stays out and its reason says so.
- A short typeset page that is a bot wall («Just a moment...») is a FAILED DOWNLOAD - re-fetch it -
  not a scan to OCR. `sidecar` asks the same questions; it used the length alone.
- `krokai mutate` also cuts a blessed quotation where a drafter cuts it: at the comma before
  «, if ...» / «, unless ...», and after an opening negation or condition. Its older condition cut
  mostly stopped mid-clause, which no drafter does.

### Fixed

- A quotation that stops right before «if ...» («...during that vacation» + «, if the student has
  completed ...») is TRUNCATED_CONDITION, as one that stops before «unless ...» already was.
- A quotation that starts right after an opening «Subject to ...,» or «In the absence of ...,» is
  TRUNCATED_OPENING, as one that starts after a negation already was. The condition counts when the
  comma right before the quotation closes it and it is at most 12 words long. Openers such as «If
  ...,», «Where ...,» and «When ...,» are not read: measured on the law corpus, about half of their
  places are not conditions.
- An empty extraction no longer wins over a short one from the other PDF engine: with pypdf absent, a
  short PyMuPDF text used to come back empty.

## [0.25.0] - 2026-11-25

A quotation cut at ONE edge is no longer graded ALTERED. Put next to the sister project's own
checker on a copy of a real matter (a filed petition, 129 quotations), krokai called three verbatim
quotations ALTERED with an empty explanation - each cut with a single leading or trailing ellipsis
(«...for purposes of the 180-day counting period, ...», «Where consular processing is available to
an alien...»). Without the ellipsis both checkers said VERIFIED; the sister checker said ASSEMBLED.

### Fixed

- A quotation with an ellipsis at one edge and nothing on the other side is checked as a cut:
  ASSEMBLED when its words stand in the source. Before, `check` looked at an elision only when it
  split the quotation into two pieces or more, so a one-edge cut fell to the branch that read the
  ellipsis itself as a changed tail.
- The cut fragment is still asked what an exact quotation is asked: a negation standing right in
  front of it gives TRUNCATED_OPENING, and an end that is not marked with an ellipsis but stops
  before «unless …» gives TRUNCATED_CONDITION. A short piece on the other side of the ellipsis
  («Not ... shall be admitted»), and a trailing fragment too short for the tail check, keep the
  old loud verdict - nothing would have checked them.

## [0.24.0] - 2026-11-25

The library's front door checks what comes in. Measured with 0.23.0 from PyPI on real law: two
laws waiting in the inbox and one `intake --address "8 CFR 245"` filed 8 CFR 214.3 as the NEW
EDITION of part 245 (0.0 % unchanged); the real part 245 was marked superseded, a quotation from it
came back SUPERSEDED EDITION, and `close` said ALL CLEAR. And `fetch` saved HTTP 200 answers that
are not documents: GovInfo's «Page Not Found» page (44 KB) and the «Request Access» bot wall that
federalregister.gov and ecfr.gov serve (10.6 KB).

### Changed

- `intake --address` takes ONE file. With more than one file in the inbox nothing is filed and
  every file is listed - one citation cannot be the address of two documents.
- A new edition must keep the current one's text. Under an address that already has a file, a
  newcomer that keeps less than a quarter of the current edition's text (a different document), or
  that adds nothing and is under half its size (an empty page around a site menu, a cut download),
  is refused: nothing is filed and nothing is marked superseded. `--allow-low-overlap` is the
  user's word, after reading both, that it IS the new edition. Measured on 28 real new editions
  of the same documents (USCIS Policy Manual, eCFR, re-fetched three months apart): none refused;
  the most rewritten kept 43 % of its text.
- `fetch` refuses an HTTP 200 that is not the document: a redirect to the publisher's home page,
  or a page whose own title is an error or bot-wall title («Page Not Found», «Request Access»).
  An error word in a law page's body never refuses it.
- The revision row in `intake` says how much of the old text the new edition kept.

## [0.23.0] - 2026-11-25

Copies disagree. When one document is on the disk more than once and one copy is an OCR text
layer - a second OCR run of one scan, the text extracted beside its PDF - krokai answered from
whichever copy its search met first and never read the other. Measured on a copy of a real
matter's law library: the two OCR readings of one decision disagree on 12.6 % of their number
tokens, those of another on 16.1 %, so whether a quotation with a date verified depended on which
copy happened to be read.

### Added
- Copies of one document are recognised by their text, never by their names: most of their
  sampled five-word shingles in common, at a similar length. Only pairs where one side is an OCR
  text layer are compared - between two typeset texts the same measurement found dated revisions
  of one FAQ and two renderings of one manual chapter, a version or a rendering rather than a
  misread (superseded editions stay with the law register).
- A quotation whose words stand in a file with such a copy is asked again inside each copy alone:
  the copy agrees, disagrees (one clean, the other not), or does not hold the passage. The copies
  of every file holding the exact words are asked, so a reprint that sorts first cannot hide them.
- `check`: a console line for the quotations the copies disagree on and one for those every copy
  confirms (tiers A+B), a REPORT.md section with both readings (`quoted «…», <file> reads «…»`), a
  note under a flagged row, `copies` on every `result.json` row and a `copies` count.
- `quote`: the other copy's answer - `COPIES DISAGREE` with both readings, or `second copy` when
  it agrees.

Advisory, like the OCR label: no verdict and no exit code changes - on the copy of a filed
petition every verdict row and both exit codes were identical before and after. Not covered yet:
`appendix`, `bank add`, `coverage` and `review --audit` do not ask the copies, and a disagreement
between two typeset texts is not reported.

## [0.22.0] - 2026-11-25

A match in an OCR text layer says so. Many law PDFs are scans with an invisible text layer drawn
over the image by an OCR engine; krokai compared quotations with that layer and printed VERIFIED
exactly as it does for typeset text - but the words are what the OCR engine READ, and a misread
digit or name makes a wrong quotation verify and a right one fail. Measured on a copy of a real
matter's law library: 38 of 100 text PDFs were such layers (504 pages), and two OCR copies of one
decision disagreed on 11.7-13.8 % of their number tokens.

### Added
- What drew a PDF's text - typeset glyphs, an OCR layer, or a mix (with the OCR pages) - is read
  from the text render mode (3 = invisible), counted on the extraction pass pypdf already runs, or
  by PyMuPDF when pypdf is absent. Kept beside the text cache; a cache from an older version gets
  its layer measured once. Text produced by krokai's own OCR repair of a broken Type 3 file
  carries the same label.
- `check`: a console line per kind (clean / flagged / NOT FOUND in tiers A+B read from an OCR
  layer), a REPORT.md section listing those rows and the OCR sources, `ocr_layer` / `ocr_cited`
  on every `result.json` row and an `ocr_layers` list. A flagged row in an OCR layer says the
  difference may be the OCR's misread, not the drafter's.
- `quote`: a match in an OCR layer is labelled, with the instruction to check numbers, dates and
  names against the page image; a NOT FOUND whose cited source is an OCR layer names the file.
- `library`: lists the sources whose text is an OCR layer, with their pages.
- The NOT_FOUND ladder (cause 3) and the assistant block name an OCR misread.

Advisory only: no verdict and no exit code changes. Not detected: an OCR engine that draws its
text visibly (the page then looks typeset), and a small OCR'd image (a seal, a letterhead) on a
typeset page. A mixed file names its OCR pages, not the page a quotation matched on.

## [0.21.0] - 2026-11-25

Superseded editions look superseded. When a new edition of a provision arrives, the old file keeps
its plain name and the new one is `<stem>__revN` - and the old index row stayed exactly as it was, so
a person or a model browsing the library took the old law for the current one. A quotation of it was
caught; a paraphrase never is.

### Added
- **The old edition's index row is marked** `🔴 SUPERSEDED` and its note names the current file
  (`intake` writes it on every revision, and repairs an index written before the mark existed, even
  with an empty inbox). Names cannot carry the pairing: in a real matter `8-CFR-245__rev2.xml`
  replaced `8-CFR-245-Adjustment-of-Status.xml`.
- **The edition's own date.** «Edition / as of» used to repeat the fetch date; it now holds the date
  the publisher prints for the text, read only from shapes measured on a 318-file law corpus or seen on
  the live site: an eCFR point-in-time URL, a govinfo package year, «Current as of» (USCIS Policy
  Manual), «United States Code, YYYY Edition», «current through Public Law …», «up to date as of». A
  bare «as of», «effective», «Last updated» or «revised as of» is never read - each turned up inside the
  law's own text with two or more different dates per file - and a phrase giving two different dates
  records nothing. «Retrieved» is now the fetch day. The register keeps every edition's date.
- **`check` lists revised provisions** with their current and older editions, and the draft
  paragraphs that cite one of them WITHOUT a quotation - where a paraphrase of the old law would sit.
  REPORT.md and `result.json` (`editions`); never in the exit code.
- The assistant block and a new index say what a SUPERSEDED row means: quote and paraphrase the
  current edition, or the edition in force on the date that matters, and say which.

### Fixed
- **A correct quotation of the CURRENT law came back SUPERSEDED_EDITION** (dangerous) whenever the
  words were in both editions and the old file sorted first - which after a revision is most of the
  text. `check` now re-asks the question with the superseded files blanked out, on the direct path and
  at the cited address; a quotation found only in the old edition is still SUPERSEDED_EDITION, and its
  note now says what the current edition holds.
- **«Arrived later» is no longer «newer».** A point-in-time fetch for an EARLIER date became the
  current edition and graded today's law SUPERSEDED. When both publisher dates are known, an older
  arrival is kept as a superseded edition (`⚠️ OLDER EDITION`, not a 🔴 revision).

## [0.20.0] - 2026-11-24

Gap and conflict markers. A model drafting from incomplete evidence fills the hole with fluent prose,
and when two exhibits disagree it picks one without saying so. The assistant block now tells the
drafter to write a fixed marker instead; `check` lists every open marker and names each one that
vanished, with the sentence now standing in its place; `close` refuses while a filed document carries
one.

### Added
- **Markers.** `[MISSING: what is missing]` where the evidence runs out, `[CONFLICT: Exhibit 8 vs
  Exhibit 11 - what differs]` where two exhibits disagree; `[НУЖЕН ДОКУМЕНТ: …]` and `[КОНФЛИКТ: …]`
  read the same. A fixed vocabulary, because legal text is full of brackets: measured on a copy of a
  filed petition, its version chain, a draft archive and the law corpus, no bracket opened with these
  words - `[sic]`, `[emphasis added]`, `[filing date]` and alteration brackets are never markers.
- **`check` lists them per file** (filed and guide drafts one line each, research notes one line)
  beside the «NOT examined» block, in REPORT.md and in `result.json` (`markers`). They never reach
  `check`'s exit code: a draft mid-work is supposed to carry markers, and punishing them teaches the
  drafter to stop writing them.
- **A marker that vanished is named, with the sentence now in its place** - replaced, deleted,
  reworded, or «its place cannot be found». `check` remembers each marker in `.krokai/markers.json`
  inside the matter: the marker note itself and hashes of the six words around it, no surrounding
  prose. The same six words are looked for in the other filed and guide drafts, so a version copy
  (Final16 → Final17) that wrote a marker over is named too; an older copy that never had a marker
  added later is not. Each vanished marker is named once.
- **`close` [7].** Open markers in a filed (tier A) document make the round 🔴; guide and research
  markers are listed, never gated; a marker gone since the last `check` is 🔴 until a `check` has
  named it. `close` still writes nothing. On the filed petition this changed nothing: its filed tier
  held no marker.

### Fixed
- **`close` could never say ALL CLEAR in a matter made by `init`**: the library check counted
  `law/INDEX.md` itself as an unindexed source. No test had ever asked for a clear round.

## [0.19.0] - 2026-11-24

A citation written with the WORD - «INA Section 245(k)», «8 C.F.R. Section 204.5(h)(3)», «8 U.S.C.
Section 1255(k)» - now reaches the same address as its «§» twin. Measured on a copy of a filed
petition: 111 references written that way had no address, so the quotations beside them were never
checked against the provision they cite.

### Added
- **The word in place of «§».** The packs read «INA Section N», «INA Sec. N», «N C.F.R. Section N»,
  «N C.F.R. Part N», «N U.S.C. Section N», and the Act named after the number («Section 245(k) of the
  INA», «§ 203(b)(2) of the Immigration and Nationality Act»). `check`'s address layer, its NOT_FOUND
  triage, `bank add`, `quote`, `library --suggest-fetches` and `coverage` (its own parser, and its
  built-in controls now include the word form) all see them. On the filed petition: 18 quotations moved
  from «no nearby citation» to an address confirmed at the cited statute.
- 🔴 **«of the Act» still binds to nothing in `check`.** «The Act» is whatever the document defined,
  and statutes that amend the INA number their own sections in the same range (the REAL ID Act's
  subsection 101(a) amends INA § 208(b)(1)); reading «section 101(a)(3) of the Act» as INA § 101 would
  accuse a correct quotation. A bare «Section N» binds to nothing, as before.

### Fixed
- **A CFR part keeps its letter.** «8 CFR § 274a.12» was keyed as part 274 - Seizure and Forfeiture of
  Conveyances - instead of part 274a, Control of Employment of Aliens; in a corpus holding part 274 a
  correct quotation read FOUND_ELSEWHERE. Same in `coverage`.
- **An INA section number has three digits.** «INA 2450» no longer mints the key of section 245.
- **The address repair reads every file behind a key, strongest containment first.** It read the
  first ten, sorted by name; 8 U.S.C. § 1101 resolved to 36 files of that petition's corpus and the
  statute was the 14th, so a correct citation of § 1101(a)(13)(A) was reported FOUND_ELSEWHERE.
- **An elided quotation is re-checked at the cited address.** The repair tested the whole quotation,
  ellipsis included, which no file contains; an ASSEMBLED quotation met first in the enacting public
  law was reported FOUND_ELSEWHERE beside a correct 8 U.S.C. § 1225(a). It now asks `check`'s own
  question - one file holding every fragment, in order, and what the gaps hide - inside the files at
  the address (`verify.elision_verdict`, one definition for both).

On the filed petition, old vs new: the same 129 quotations, the same exit codes (`--strict` 1,
`--strict-address` 5), no new FOUND_ELSEWHERE; one VERIFIED became PUNCTUATION (at the cited statute
the quotation differs only in its quotation marks).

## [0.18.0] - 2026-11-24

A clean `krokai check` meant «what was examined is clean» and was read as «everything is clean». A
quoted phrase under the extractor's minimum length (`min_quote_length`; «sustained national or
international acclaim» is 43 characters against 45), a Cyrillic phrase skipped on request, and a
paragraph that cites the law without quoting it were never examined - and never mentioned. The
report now says, file by file, what it did not look at. No verdict changes and no exit code
changes: shown by running the previous release and this one on the same matter, which give
identical verdict rows.

### Added
- **`check` says what it did NOT examine, file by file.** Before the verdict table: for each file
  in tiers A and B (one total line for tiers C and D), how many quotations were examined; how many
  quoted phrases of two or more words were shorter than `min_quote_length`, and how many of those
  stand beside a citation of law; how many Cyrillic phrases `drop_cyrillic_quotes` skipped; and how
  many paragraphs cite the law while carrying no examined quotation. A heading, a line ending with
  a colon or a bare citation right before a quotation, and a bare citation line right after one,
  count as carrying it - a plain 140-character ring was tried first and miscounted paraphrases
  both ways. `REPORT.md` lists the phrases and paragraphs (the short phrases beside a citation
  first: check those with `krokai quote` and confirm the file it names is the provision you cite),
  and `result.json` carries them under `not_examined`.
- **These counts never reach the exit code.** A short quoted term and a paraphrase are ordinary
  legal writing; a gate on them would reward deleting citations, the one thing that makes a claim
  checkable. They are a reading list, not a finding.

### Fixed
The self-test's publish check «no undocumented identifier or secret literal anywhere in the tree»
read every file under the folder, including a maintainer's notes that git ignores and never
publishes. In the maintainer's own working folder it therefore failed on every run while a fresh
clone passed, so every verdict on the code needed a copy of the tree - and a line that is always
red is the line a reader learns to skip. Nothing a user installs from PyPI changes: an installed
copy skips this check and says so.

- **The publish check reads what git would publish.** It leaves out only the paths git itself
  lists as untracked AND ignored (`git ls-files --others --ignored --exclude-standard`) and prints
  them; a tracked file is read even when an ignore pattern matches it, so ignoring a file cannot
  hide one that is already on its way out. With no git, or in a folder inside a larger working
  tree, every file is read as before.
- **The scope is proved in the same run.** A throwaway repository holds the same planted value in
  an untracked file, a force-added ignored file, an ignored folder, an `info/exclude` entry, a
  nested `.gitignore` and a folder with a non-ASCII name; the check must report exactly the first
  two, read everything once git is gone, and remove the repository afterwards (git writes its
  objects read-only, which a plain `shutil.rmtree` silently leaves behind on Windows).
- **Its git calls ignore a hook's variables.** Every git call of the check clears the variables
  git hands to a hook (`git rev-parse --local-env-vars`). Measured: during a partial commit git
  gives its hook `GIT_INDEX_FILE` as an absolute path, and the proof's `git add` would otherwise
  have staged its planted files into the commit being made; the proof itself runs with such a
  variable set and fails if anything is written there. Not yet true of `krokai upgrade`,
  whose git calls still inherit them - one of its self-test checks fails when the suite runs
  from a hook.

## [0.17.0] - 2026-11-23

`krokai review` through ai-second-opinion (the review harness) exited 1 on a round in which nothing
failed. The command line between the two still matched; the drift was in the output folder. The
harness writes files for itself beside the reviewers' answers, and krokai graded every one as a
reviewer that FAILED. Measured end to end through the harness as installed and as published
(v1.125.0), with no model called: `REPORT.md`, `HANDOFF.md`, the harness's own quote check of an
answer (`<CHANNEL>.quote-verify.md`) and, in its newer code, `PROGRESS.md` - four FAILED rows, exit
1, on a clean answer. `review --dry-run` returns before the harness is called, so nothing had ever
exercised this path.

### Fixed
- **Which files are answers now has one home** (`krokai/roundfolder.py`), shared by the grading of
  a round and by the quotation audit; the two kept separate lists, and the lists differed. When
  the harness leaves its own record of the round (`diagnostics.json`, schema
  `model-orchestration/diagnostics/1`), that record decides: it names the file each channel wrote,
  and only those are graded. A second attempt or a copy of the winning answer is not a second
  voice; a `never_read` channel stays unread. A file the record does not claim is named aloud and
  not graded - the next file the harness adds shows up there instead of as a failed reviewer. A
  record from a previous round, or in a schema this version does not know, is said and not used;
  without a record (answers pasted by hand, another harness) files are judged by name, as before.
- **A harness that leaves no answer is a failed round, never a clean one.** A harness that crashed,
  refused its arguments or had every channel fail produced zero rows, and `krokai review` exited 0
  under `OK 0 · DIRTY 0 · FAILED 0`. It is now a FAILED row that carries the harness's exit code
  (`HARNESS_NO_ANSWER`, or `HARNESS_CRASHED` with the harness's own error), and the exit is 1.
- **The audit after a round reads exactly the answers that round graded.** It listed the folder
  again, so in the reused default folder (`reviews/round`) it also audited a previous round's
  answers and the harness's own files, which the grading had skipped.
- **krokai finds the harness where it is installed today.** Its first install route is a Claude
  Code plugin, kept per version under `~/.claude/plugins/cache/review-channels/model-orchestration/`;
  the installer also writes `~/.agents/skills/model-orchestration/`. Three of the four places krokai
  looked (`~/ai-second-opinion/orchestrate.py` and two alike) stopped existing when the harness
  moved into `plugins/`. A candidate may now be a pattern: the newest version that Claude Code has
  not retired (`.orphaned_at`) wins. Anywhere else, `KROKAI_REVIEW_HARNESS` still decides.

### Tests
- The self-test reproduces the measured folder (the harness's live layout and its v1.125.0 one)
  and runs `krokai review` through a stand-in harness that takes the harness's own required
  arguments and writes that layout: a clean round exits 0, an invented quotation still exits 5, a
  harness that writes nothing exits 1. Against 0.16.0 the new checks fail.

## [0.16.0] - 2026-11-23

A packaging release; the checker itself is unchanged. Two defects that needed no code change to
appear were measured on 2026-11-23: `pip install "krokai[all]"` - the line INSTALL.md recommends -
installed **krokai 0.8.6** instead of the current release on Python 3.15 and printed "Successfully
installed"; and CI on `main` had gone red because GitHub's `ubuntu-latest` became Ubuntu 26.04, for
which there is no Python 3.9.

### Changed
- **Python 3.11 or newer.** 3.9 and 3.10 are end-of-life (2025-10-31 and 2026-10-01); GitHub's
  current Ubuntu image cannot install 3.9; PyMuPDF 2.x and current onnxruntime start at 3.11; and
  pip on 3.9 cannot use the Windows certificate store, so behind a TLS-inspecting antivirus it
  installs nothing at all. On an older Python, pip skips this release and installs 0.15.0, the last
  one for it - a working tool that gets no more fixes.
- **`[all]` is now `[pdf]` + `[docx]` + `[fetch]`, and the `[ocr]` extra is gone.** Since 0.9.0
  both named onnxruntime, which ships wheels only - no sdist - and only for the Pythons and
  platforms it has built. Where it had none, pip did not fail: it walked back to the newest krokai
  whose `[all]` it could satisfy, 0.8.6. Resolved against the live index for 0.15.0, that was every
  platform on Python 3.15, macOS on 3.14 (onnxruntime dropped Intel Macs, and its Apple Silicon
  wheels need macOS 14) and Windows on ARM below 3.11. An environment marker cannot close the
  class - there is no marker for musl, an old glibc, a macOS release or a free-threaded build - so
  OCR is now its own command, `pip install rapidocr onnxruntime`. It names no krokai: where there
  is no wheel it fails loudly and leaves krokai alone. `pip install "krokai[ocr]"` still installs
  this release, with pip's warning that the extra no longer exists; `doctor` prints the OCR command
  and says why it is separate.
- **PyMuPDF is imported as `pymupdf`.** Since PyMuPDF 2.0, `import fitz` raises a FutureWarning
  ("The `fitz` API is deprecated and will be removed in future"). When it is removed, every
  `import fitz` would read as "PyMuPDF is not installed": doctor saying MISSING on a machine that
  has it, and the two-engine cross-check dropping to one engine without a word. One loader,
  `krokai/_pdfengine.py`, tries `pymupdf` and falls back to `fitz` only for installs older than
  1.24.3. A self-test hides the old name and requires PyMuPDF still to count and still to read a
  PDF.

### CI and release
- The matrix runs Python 3.11 to 3.15 on Ubuntu and 3.15 on Windows. A new job, `installed-all`,
  installs the BUILT wheel with `[all]` exactly as a user would - a local wheel file cannot be
  backtracked, so an extra that stops resolving turns CI red - on 3.11, 3.14, 3.15 and Windows
  3.15; it checks that the installed krokai is the one just built, runs the suite and `doctor`, and
  fails if anything still imports PyMuPDF as `fitz`. It replaces the job that installed three
  libraries by name, which is why CI never saw the downgrade.
- `publish.yml` runs the whole self-test workflow before anything else and uploads only from a
  `v*` tag, which must name the version being built; a manual run is a rehearsal that stops before
  the upload. Before this, a tag published after one Python passed while the full matrix ran in a
  workflow nothing waited for.
- `pypa/gh-action-pypi-publish` is pinned to the commit of v1.14.3 instead of the moving
  `release/v1` branch; `actions/checkout` is v7 in every job (three still ran v4, forced onto
  Node 24 with a warning); actionlint is pinned to a release instead of `:latest`.
- The self-test reads the Python floor back from `pyproject.toml`, `INSTALL.md`,
  `INSTALL-FOR-AI.md`, the version classifiers and the CI matrix, so the five cannot drift apart.
- `.gitignore` also names a maintainer's local assistant files (`CLAUDE.local.md`, `.claude/`,
  `.mcp.json`, `private/`): the file that keeps them out today is not cloned.

### Known, not changed here
- PyMuPDF 2.0 and later require onnxruntime themselves, so the PDF engine pip picks now depends
  on the Python: 2.1 on 3.11-3.14 on Windows, Linux and Apple Silicon; 1.28.2 on 3.15 and wherever
  onnxruntime has no wheel. Both pass the suite; their extraction on real filings has not yet been
  compared.

## [0.15.0] - 2026-09-01

The petition layer. Two commands that turn the bank into a filing and turn a downloaded precedent
into proof that the download is the one you meant. Every step measured against a failure mode
paid for in the sister project - an appendix hand-compiled from stale memory instead of the
current corpus, and a `Matter of Smith` opinion that was actually a different Smith with a
different disposition. String equality on the file name said VERIFIED both times.

### Added
- **`krokai appendix [<bank>...] [--side pro|con|any]`** builds the legal appendix ("Нормативная
  база") from banked entries with a FRESH `check()` at build time. Every entry re-verified against
  the current corpus, right now - no cache, no "was VERIFIED yesterday" shortcut. Included entries
  are grouped by kind (CFR / USC / INA / Public Law / Federal Register / USCIS Policy Manual /
  other); every excluded entry lands in a loud EXCLUDED section that names the fresh verdict and
  points at the six causes of a false `NOT_FOUND`. Silence is what turns a dropped proviso into a
  filing defect, so exclusion is named, never silent. Default `--side pro` (the appendix that goes
  in the filing); `--side con` is for internal review documents the drafter labels as such; there
  is no `--side both` on purpose. Exit codes: 0 clean, 1 with `--strict` when anything was
  excluded, 3 when no bank has any entry. `--out FILE`, `--json` for the stats, `--strict` for CI.
- **`krokai fetch-precedent <URL> --party X --subject Y --court Z`** downloads a court decision
  AND requires the party, subject and court tokens to appear in the first 200 KB of extracted text
  before the file is kept. Any missing token means the download is deleted from the inbox
  immediately - a wrong file sitting in the inbox becomes an `intake` candidate at the next round.
  Case-insensitive and whitespace-collapsed, so a wrapped caption still matches. Successful writes
  land in `<matter>/precedents/` (override with `--into`) and stamp
  `verified_criteria: {party, subject, court, verified_at, search_head_bytes}` into the
  `.meta.json` so a later reader can see what the file was checked against. Distinct exit codes
  per failure stage: 2 = empty criterion, 3 = download refused, 4 = extraction failed,
  5 = criteria not found. No `--force` flag by design.

### Why this matters (measured, not asserted)
- **The appendix a filing carries had to be built from what is on disk NOW.** The sister project
  measured 8 CFR 245 replace "alien" with "noncitizen" between the round the bank was written and
  the round the filing was due - 32 sentences gone, and every affected quotation would have come
  back `NOT_FOUND` correctly quoted and unverifiable. A hand-compiled appendix does not notice a
  revision; this one does, because every rebuild re-runs `check`.
- **`Matter of Smith` opened as "another Smith".** The URL was correct, the file name reasonable,
  the byte hash stable across days. Only reading the extracted text catches it - and reading it
  MUST happen before the file lands in the precedents folder, or the next `intake` accepts a wrong
  primary source. That is what this command's refusal is for. There is no `--force` because the
  wrong-file failure has no benign shape.

### Fixed
- (nothing regressed from 0.14.0; the release is additive.)

### Notes
- Design record: `legal-toolkit/r79-aos-functionality-study.md` §5-6 (AOS `appendix_gen` and
  `fetch_precedent` as models), §8 G-F, §9 (plan), §12 C-6 (Ф4 delta - `package_check`,
  `pkg_diff` and `delivery_diff` deliberately deferred to when multi-round deliveries exist).
- New module count: two (`krokai/appendix.py`, `krokai/precedent.py`). Selftest suite gains
  `suite_r79_phase4` (43 pins) covering `verify_criteria` axes (case, whitespace, head window),
  `build_appendix` end-to-end (included / excluded / grouped / side filter / missing bank),
  and the CLI argparse contract for both commands.

## [0.14.0] - 2026-09-01

The push half of "found a hole → know what to do". Naming a `NOT_FOUND` or a missing bank source
is half of the answer; the other half is *how to fetch that specific source*. Until now the
assistant reading the ladder under `NOT_FOUND` was on its own for the URL - and an assistant
that has to hunt for a URL either invents one or gives up. Measured in the sister project: two
rounds in a row lost because the assistant "did not know where to download from". This release
hands over the exact command, for every citation kind whose publisher has a stable
request-level URL, and says browser-only for the ones that do not - the honest split rather
than an invented URL for a 403 site.

### Added
- **`krokai library --suggest-fetches`** - for every banked entry whose source is not on disk,
  print the ready-to-run `krokai fetch <URL>` command. Implies `--bank`. Address kinds with a
  stable URL (`usc`, `fr`, `publaw`, `cfr`) print the command; kinds behind an anti-bot layer
  (USCIS PM, policy memoranda, FAM) print a yellow caveat naming the specific site behaviour
  and the browser-plus-`intake` fallback. No invented URLs.
- **`krokai quote` prints the fetch command under `NOT_FOUND`.** The first cause on the ladder
  is "the source was never downloaded" - and the tool has the information to name the exact
  command. Only fires when a recognised citation sits next to the quotation and its kind has a
  stable URL; silence is correct otherwise. Capped at three commands per quotation so it does
  not become a wall.
- **`krokai doctor --probe-sites`** - opt-in, off by default. The ONLY doctor knob that touches
  the network. One request each to the four known-good URLs (govinfo/uscode, govinfo/fr,
  govinfo/plaw, eCFR versioner API) and the bonus lookup of `latest_issue_date` for title 8 -
  the value the `cfr` suggester's `{DATE}` placeholder needs. Prints status codes and redirects;
  never changes the doctor's exit code because a live probe that flips a status line teaches
  the reader to skip the probe.
- **`SITE-ACCESS.md` in the matter root, created by `krokai init`.** A per-matter record of
  which official publishers are reachable and which are behind an anti-bot layer, with the
  known-good URL forms measured against reality on 2026-09-01. Meant to be updated: the first
  time you hit a wall, add a row so the next round does not spend time on it. Never
  overwritten by re-running init (a matter with notes here has paid for them).
- **`krokai/suggest.py`** - the new module. `suggest_for_key(key)` returns a `FetchSuggestion`
  with the URL, the command, a one-sentence note and a machine-readable `caveat`
  (`requires_date` / `browser_only` / None). Six kinds handled: `usc`, `ina` (routes through
  its USC twin), `fr`, `publaw`, `cfr` (URL carries `{DATE}` placeholder plus a note), `pm`
  (browser-only), `pmnum` (browser-only). Kinds not in the table return None so a caller can
  fall through silently - the alternative would be to invent a URL, and this module exists to
  prevent exactly that.

### Notes
- **Every URL template was measured, not guessed.** `_uscode`, `_fr` and `_publaw` all returned
  a document to plain `requests` on 2026-09-01; `_cfr` requires the eCFR versioner API's date
  because the browser interface redirects to `unblock.federalregister.gov` (measured); `_pm`
  and `_pmnum` return 403 (measured). Kinds without a stable request-level URL are named as
  browser-only rather than papered over with a plausible URL.
- **`library.RECIPES` and `suggest.template_for(...)` are kept in sync on purpose.** The
  library page is the human-facing recipe list; the suggest table is the machine-facing one.
  A divergence would be a defect the self-test names, and one place values were copied out of
  the other is exactly the two-homes-for-one-subject rot the toolkit measures elsewhere.

## [0.13.0] - 2026-09-01

The coverage layer. `krokai check` and its address fold answer *"are these words really in the
source you cited?"* - which catches fabrication and cannot see mines. This release adds the
second-order questions the string check was never going to answer: is the ground the drafter
stands on ground the bank marks HOSTILE, is a rule the bank holds FOR US missing from the
argument, is the drafter SUMMARISING a rule the bank has the exact wording of, and are the bank
entries themselves in a state to be cited responsibly. The four are `krokai coverage <draft>`, and
each is paid for by a measured incident in the sister project: a filing that rested on
8 CFR 214.2(f)(8)(i) as its own affirmative support while the bank marked the same paragraph as
against us; a rule cited by shorthand where the bank had the verbatim quotation sitting right
there; and hand-written entries with no applicability boundary getting cited wider than they
permit.

Plus the inventory the other side of the account demanded: `krokai library --bank` and a new
[6] block in `krokai close` cross-reference the corpus with the bank, so files that were
downloaded and never analysed become visible next to bank entries whose source is missing. Both
are the silent-hole shape and both must be visible.

### Added
- **`krokai coverage <draft ...>`** - the four findings in one command:
  - **[A] MINES** - the draft cites a rule the bank marks AGAINST us. The classic case, verbatim
    from the source project: 8 CFR 214.2(f)(8)(i) was §Π-13 in Against us, and the filing rested
    on it as its own support. Nothing about the quotation was wrong; the defect was that the bank
    knew the ground was hostile and the drafter did not. Exit 5 under `--strict`.
  - **[B] UNAPPLIED** - bank entries FOR us the draft never cites. Sometimes right (a shelf takes
    more books than any one argument uses), sometimes a rule everyone forgot. Yellow, not red.
  - **[C] PARAPHRASE ONLY** - address cited in the draft, but the bank's verbatim quotation of it
    is not there. A summary is not a quotation, and an adjudicator following the pincite finds
    words that do not match the source - the fabrication-shape this toolkit exists to catch.
  - **[D] BANK ENTRIES MISSING PIECES** - entries without an application boundary or without any
    prose saying how they apply. The gatekeeper refuses to write one without both; this is where
    hand-written entries from before the gatekeeper existed become visible.
- **A thin address extractor that keeps subitems.** `parse_addresses` returns fine keys like
  `("cfr", "8", "214", "2", "f", "8", "i")` where `citations.py`'s packs return the coarse
  `("cfr", "8", "214")`. Coverage asks a different question from `check` (*"is THIS specific
  subparagraph the one the bank marks hostile?"*), so the subitems have to survive.
- **USC ↔ INA fold at extraction time.** `8 U.S.C. § 1255(k)`, «section 245(k) of the Act», and
  `INA § 245(k)` all emit both a USC key and an INA key, so a bank entry addressed one way and
  a draft citation written the other still meet in `related()`. Mapping is authoritative (the
  title-8 sections a working immigration practice cites), one-to-one; a missing row degrades to
  «no fold for that section», never to a wrong fold.
- **Asymmetric `related(a, b)`.** Exact-equality matches always fire. Prefix matches fire only
  when the WIDER of the two is narrow enough to be a specific citation rather than a category:
  for CFR that means at least three subitem levels past the part (section plus two paragraphs),
  for USC/INA one subitem past the section. Measured motivation: a marginal note reading
  «8 CFR 214.2(f)» - the tab label of a whole subsection - was being counted as a mine against
  every specific paragraph the bank held under (f), including several the drafter had never
  touched.
- **Controls before report.** Every coverage run and every G-D inventory run clears a
  positive-plus-negative probe first: the extractor must parse a known fine key correctly,
  fold USC ↔ INA, refuse a broad-parent match, and never fold across kinds. A failure aborts
  with exit 2 rather than emitting an empty MINES section that reads as clean.
- **`krokai library --bank`** - the corpus ↔ bank inventory: sources on disk with no bank
  entry (rules the matter has yet to take a position on) and bank entries whose source is not
  in the corpus (the quotation cannot be re-checked, and its next check would come back
  NOT_FOUND - this toolkit's fabrication signal). Both directions are printed and both matter.
- **`krokai close` gains a [6] check** - the same corpus ↔ bank inventory as an end-of-round
  hygiene note. Yellow, not red: gating the round on it would teach people to bank noise to
  make the count go down. `krokai library --bank` prints the full detail.

### Notes
- Coverage does not judge quotation quality - `check` and `quote` still own that. What coverage
  adds is comparison against a decision (the bank) rather than against a text (the corpus).
- The bare `## For us` / `## Against us` heading names are structural: coverage reads them to
  classify entries. A bank predating the sections is treated as `side=None` and its entries
  participate in [D] and the G-D inventory but not in [A]/[B]/[C].

## [0.12.0] - 2026-09-01

The write gatekeeper. Until now the bank's header said "verbatim only, after someone opened the
source" and nothing enforced it: `krokai bank` was a status view, and every entry was typed - by
a person or, worse, by a model, which PRODUCES text rather than copying it. The source project
measured the cost of that: an assistant re-typing six banked quotations by eye lost two markers
of six. The new door takes two anchors - the opening words and the closing words - and writes
the slice of the source between them. The text of the quotation is never in the arguments, so
there is nowhere to mistype it.

### Added
- **`krokai bank add`** - the gatekeeper. Its guarantees, each construction rather than effort:
  the start anchor must be unique in the file; a repeated end anchor is refused with every
  occurrence listed rather than guessed (`--to-nth N` chooses explicitly, and stays in the
  command history); the slice's edges are printed plus what the source says NEXT, with a loud
  warning when the continuation opens with a connector; the verifier runs BEFORE the write and
  a verdict outside `CLEAN` refuses it - a slice that stops one clause short of `except as
  provided…` comes back `TRUNCATED_CONDITION` and is not written (no override flag: a
  documented escape becomes the default); the address is resolved to the source file through
  the citation packs, so "found somewhere" cannot be banked under someone else's address; the
  entry records the neighbours, the reproducing command as its re-check recipe, the verdict at
  banking, and that the text was sliced, not typed. Dry-run is the default; `--apply` writes,
  then re-reads the file from disk and proves the entry landed exactly once.
- **`--kind guidance`** for sources with no code address (policy manuals, memoranda): the
  address must NOT parse as a code citation - otherwise a CFR quotation could be laundered
  under a guidance label past the address binding - must carry a year, must demonstrably match
  the file's name or header, and the entry records the source file's sha256.
- **`krokai bank dismiss "<fragment>" --why "<reason>"`** - tick ONE open queue line without
  banking it. The fragment is matched against the queue's quotation lines only; a fragment
  matching several lines is refused, because one reason cannot cover two decisions; the reason
  has a floor, because «not needed» teaches nothing three weeks later.
- **The queue closes BY the write.** A successful `--apply` ticks every open queue line the
  banked quotation covers, naming the entry id. Containment has floors - all substantial
  fragments contained, at least one long one - because a stock legal opening shared by two
  different provisions once closed both lines.
- **A bank ledger, and `krokai close` now reads it.** `Bank revision: <date> - entries: N` is
  refreshed in the header on every gatekeeper write; a new close check compares it with the
  body. A body SMALLER than the ledger - an entry deleted between writes - fails the round:
  the bank is append-only by rule, and a rule enforces nothing.
- **The bank template now carries both side sections** - `## For us` / `## Against us` - so
  "the against-us section is not optional" is structure, not prose, and `--side pro|con` has a
  target. A bank predating the sections gets them created on first write.

### Changed
- `krokai bank` grew subcommands. The bare command is still the status view (now also flagging
  a ledger/body disagreement); the old positional `krokai bank "<text>"` is now
  `krokai bank status "<text>"`. The queue header and `krokai close` name the two new commands
  instead of describing hand edits - the tool's own mouth teaches the new door.

## [0.11.0] - 2026-09-01

The harvest release: a sister project's paid-for citation lessons were adjudicated against this
toolkit line by line, and everything that survived probing landed here. The headline is a root
`AGENTS.md` — the working discipline for an AI assistant using krokai — delivered three ways
without creating a second rotting copy: the file at the repository root (Codex/Cursor read it
automatically), a bare-import `CLAUDE.md` bridge beside it (Claude Code reads `CLAUDE.md`, not
`AGENTS.md`, and a backticked `@path` is a literal, so the bridge line is bare), and a new
`krokai agents` command that prints the wheel's force-included copy for the pip user, who never
sees the repository. The matter-side assistant block gains one pointer line instead of a copy.

### Fixed — probe-proven (every one started as a RED probe through the real pipeline)
- **A faithful quotation of a source that itself prints `[sic]` came back PARTIAL.**
  `strip_markdown` cuts editorial marks from the quotation — right for the common case, the
  drafter's own annotation, which is in no source. But a court reciting a government typo prints
  the `[sic]` on its own page, and the tool punished exactly the practice it exists to protect.
  `check()` now runs one more pass with the marks kept when the stripped comparison is not
  clean, and takes it when it lands clean — or on a TRUNCATION verdict, which only arises from
  a located span and is therefore proof the marks belong to the source (found by enumerating
  shapes against the fix itself: a quotation truncated before its proviso that includes the
  source's own `[sic]` must say `TRUNCATED_CONDITION`, not a `PARTIAL` stripping artifact). A
  quotation that OMITS the source's `[sic]` still comes back loud — cutting a character of the
  source remains report-worthy.
- **No excision is silent any more.** Stripping `[sic]`/`[OPENED]`-class marks from a quotation
  left no trace anywhere; "matched as written" and "matched after surgery" were
  indistinguishable. The detail now says which marks were stripped — or that a mark matched as
  the source's own text — added once in `check()` above all of the tree's returns, because a
  note added on one branch of twenty is the R50 defect by construction.
- **The mutation generator was narrower than the checker it grades — twice in one round.**
  `_LIMITER_IN` demanded a comma, so a quotation cut before `; provided that` — a form the
  checker catches — was never generated; the first repair hand-copied five of the checker's
  twenty-plus limiter words, which is the same defect smaller. The generator's width is now
  built from the checker's own `LIMITER_RE` and cannot drift on its own. The synonym bank also
  tests `alien` ↔ `noncitizen` — the pair that actually swaps in official usage (the USCIS
  Policy Manual updates page carries BOTH replacement directions in its history, checked live)
  — instead of a substitution no reviewer would make. No direction is asserted: the first
  version of that comment asserted one, and it was contradicted by the live page within hours.
- **`verdicts.py` pointed readers at a module that never shipped** (`see judge.py` — the fourth
  measured dangling-pointer incident). The paragraph now states the headnote-under-pincite
  limit honestly: a stated limit, not a missing detector; until a pincite-vs-page reader
  exists, that class is a human check, not a tool result. A new self-test pin resolves every
  directive docstring pointer against the tree.
- **The mutation catalogue claimed a `wrong-address` row that no code implements.** The class
  is structural, not an omission: `check()` receives no claimed address, so the bank has
  nothing to falsify — it belongs to the address layer (`FOUND_ELSEWHERE`), which has its own
  suite. The catalogue now says so, and two new pins keep the catalogue and the implemented
  set equal in BOTH directions.
- **The assistant snippet said "four causes" while the code ships `SIX_CAUSES`.** The snippet
  ladder is now the code's ladder, and a pin counts its rungs against `len(SIX_CAUSES)` instead
  of trusting either prose.

### Decided — and pinned so the decision is not "improved" away
- **A running header welded mid-sentence stays a loud alarm.** `«…677 Interim Decision #2282…»`
  inside a quotation span comes back OPERATOR: a false alarm about a real corpus defect. An
  automatic excuse for header-shaped insertions would also excuse a real edit of the same shape
  — the exact hole the R76 mandatory-group fix in `FOOTNOTE_RE` closed. The cure is in the
  corpus copy; cause 3 of `SIX_CAUSES` now names the welded-header and wrong-projection
  (full text, missing footnotes) cases, and a pin keeps the alarm loud.

### Fixed — the review panel on this very diff (four external reviewers, before release)
- **A source-side `[sic]` between a quotation's end and its limiter blinded the truncation
  detector** (probe-proven on BOTH asking branches; the alnum twin even explained itself with
  the confidently wrong «our quotation adds `,`»). The corpus tail is now cleared of
  editorial/provenance marks before `LIMITER_RE` reads it, at both call sites. This was a
  pre-existing hole — a silently truncated condition graded `VERIFIED` — surfaced by this
  round's focus on the mark machinery.
- **The marks-kept second pass could launder a loud verdict into a green `PUNCTUATION`** when a
  provenance tag's letters collided with a real word (`[OPENED]` in place of *opened*) — and
  the promotion note then claimed the tag was "the source's own text". Two constraints close
  it: the second pass is gated on the EDITORIAL mark class only (`[sic]`-family; a provenance
  tag is never source text by definition — `normalize` now derives both classes and their
  union from one home), and it wins only on the exact-anchored verdicts (`VERIFIED`,
  `WRONG_SPEAKER`, the two truncations), never through the forgiving alnum branch. The split
  also un-punishes a faithful source-`[sic]` quotation that carries a provenance tag beside it.
- **`krokai quote` still printed the pre-R76 FOUR-cause `NOT_FOUND` ladder** while the code,
  the snippet and `AGENTS.md` said six — the tool's own mouth was the stale copy, on the
  command documented as a new user's first. The block is now printed FROM `SIX_CAUSES`.
- **`krokai init` in the toolkit's own checkout is refused** (named independently by three
  reviewers): it would have appended the matter block after the repository's `@AGENTS.md`
  bridge and scattered `law/`, `case/`, `casefile.json` through the source tree, while the
  repo self-test kept passing.
- **`neighbours()` did not learn the marks-kept pass** — after a source-`[sic]` quotation
  verified through it, the neighbour print (the whole reason a VERIFIED is shown) searched the
  stripped string and printed nothing. Same fallback, same gate.
- Stale strings that vouched for things that do not exist: the no-channel fallback and the
  registry `_doc` said `krokai consult` (the command is `review`); a `consult.py` comment
  claimed the brief's SHA-256 "is printed before dispatch" — that feature was deliberately cut,
  and a stale comment vouching for a removed feature is how a cut thing gets rebuilt;
  `FEATURES.md` said "one of fifteen verdicts" while `ORDER` holds eighteen; the `TYPESETTING`
  meaning promised header-damage coverage that actually (and deliberately) surfaces loud.

### Added
- **`AGENTS.md`** at the repository root; **`CLAUDE.md`** bridge (`@AGENTS.md`, bare);
  **`krokai agents`** prints the shipped copy in both install layouts (`data_file` resolves the
  wheel's force-included copy or the repo root). The brief's rule 10 now also demands *"what
  evidence would change your conclusion"* — measured twice independently: the one reviewer who
  was right about a disputed defect said so in that field while its verdict was wrong.
- `suite_r78` / `suite_r78_repo`: the pins above, plus delivery checks (snippet pointer line,
  `agents` exit code and content, bridge line shape) and the panel-round pins (limiter-blinding
  both branches, laundering refusals, init guard, live-ladder derivation, command names cited
  in `channels.json` resolving against the parser).



The R76 panel's deferred backlog, closed item by item — PLUS the R77 panel round (five external
reviewers on the diff itself: grokbuild + spark12cont + agy31pro + agy37flash; codex-gpt-5.5
FAILED the round with a drafting monologue and its solo re-run was deferred). Every claim was
re-verified against the code — nine by probe — before its fix; each fix is pinned with a
positive AND a negative control in `suite_r77` / `suite_r77_cli` / `suite_r77b`. Three items
were deferred again with reasons (per-site address folding needs primary-citation semantics;
the `body_head` window and the minimum-length floors need a measured corpus first), and one
panel claim was refuted on re-reading: the guard hook's "cross-drive relpath crash" cannot
trigger — the config walk starts at the edited file's own folder, so the two paths share a
mount in every constructible case. The hardening went in anyway, with a log line, because an
exception path that bypasses the log makes "dead" look like "quiet".

### Fixed — panel round (R77 panel: F-A..F-G′)
- **A digit-prefix substring no longer blesses a wrong-title file** (F-B, grokbuild CRITICAL,
  probe-proven). `file_matches(("cfr","8","1"), "18CFR-part-1.xml", "")` used to return True —
  the weak-branch substring test `"8cfr" in "18cfrpart1"` succeeded because rule 1 had no
  digit-boundary. A digit anchor now gates the weak branch when the needle starts or ends with
  a digit; the symmetric end-guard survives a future `_NUM_TAIL_RE` change.
- **A new filename-level negative guard closes rule 2** (F-B extension, uncovered by executing
  the F-B fix, probe-proven). Rule 2 (`"part{g2}"` + `any: ["cfr", "title{g1}"]`) matched the
  same wrong-title file via `_has(part1)+_has(cfr)`; the head guard could not fire on the
  empty-body probe. `reject_if_filename_names` mirrors the head-guard design and is added to
  CFR/USC rules 2 and 3 in `us-federal.json`. Real download names like `part245-ecfr.xml` are
  unaffected (the scan requires `\b\d{1,2}(cfr|usc)` — a title-declaring prefix, not a bare
  digit sequence).
- **One stray foreign cross-reference no longer rejects a true title-8 file**
  (F-A, spark12cont CRITICAL + agy37flash CRITICAL + agy31pro HIGH, probe-proven). The
  expensive symmetric direction: `reject_if_head_names` turned a genuine `USCODE-2024-section1255`
  head citing `26 U.S.C. 7701` once into UNVERIFIABLE. Now: any own mention rescues (checked
  against the whole list of matches), and a per-scan `min_count` (2 on the four citation-form
  scans) requires the same foreign title to appear twice before rejecting. Heading-form scans
  keep default 1 — an em-dash banner is a file naming itself.
  **Priced-aloud residual:** a real title-26 file whose filename lacks its own title digits AND
  whose head names 26 exactly once can now false-match an 8-key via the title-less usc rule 2.
  Narrow corner; F-B's digit boundary kills the filename-titled cases, and rule 2's new
  filename guard kills the `\d{1,2}(cfr|usc)`-prefix cases. The panel unanimously rated
  false-REJECT of true law the worse direction; this is its price, priced aloud.
- **`SENTINEL_HEAD` unifies the sentinel window across the package** (F-C, grokbuild MAJOR +
  agy37flash MAJOR, probe-proven at offset 431). Three call sites read the tool-output header:
  `run._is_tool_output`, `sidecar._current`, `exhibit_check._is_tool_output`. Two said 400
  characters, one said 2000; a probe at offset 431 was invisible to two. A single constant
  `run.SENTINEL_HEAD = 2000` is imported by all three, and a class-pin in `suite_r77b` greps
  `\.read\((\d+)\)` in `krokai/*.py` + `hooks/*.py` and asserts no literal below 2000 remains
  — the pin that stops a fourth 400 from appearing when someone forgets to import.
- **Exhibit intake refuses .doc + corrupt .docx + unknown-binary soup** (F-D, agy37flash + 3
  channels, probe-proven three shapes). `.doc` silently returned "" (references vanished);
  a corrupt `.docx` was swallowed by `except Exception: return ""`; an unknown extension
  was decoded `errors="replace"` and searched for exhibit IDs — probe-proven with a `.sqlite`
  file where the soup hit an ID by luck. Now: `.doc` and corrupt `.docx` raise `MissingReader`
  with conversion advice; `_read_text` uses an ALLOW-list; unknown binaries return "" without
  opening. The reconcile side also learned to report an empty `.docx` (valid zip, empty body)
  as unread — before, only `.pdf` had an empty-text row.
- **`krokai check-exhibits` exits 1 over unread petitions** (F-E, grokbuild MAJOR,
  probe-proven). The round's exit-code theme (kimik3/lunapro's #339 was the same shape): a
  mixed folder reported "PETITION FILES NOT READ" AND exited 0, invisible to every hook and CI
  job. Now: unread non-empty → return 1. With F-D this also means a matter holding `.doc`
  petitions now exits 1 until they are converted — deliberate. No `--allow-unread` escape flag
  (R44 registry lesson: a documented escape becomes the default).
- **Mid-name exhibit IDs report as duplicates** (F-F, grokbuild MINOR, probe-proven). Position
  parity with the admission logic at exhibit_check.py:234: `_part_after_id` mirrors
  `id_re.search(fn[:50])` and searches for a part suffix AFTER the located ID (never across
  the whole basename). Two copies of `Letter B-03 old.pdf`/`Letter B-03 new.pdf` were
  previously excluded because the whole-name scan matched the exhibit's own `-03` — the R51
  position-keying lesson repeating.
- **`neutral_cwd` uses `tempfile.gettempdir()` instead of `"."`** (F-G′, grokbuild MINOR,
  probe-proven). The old chain fell to `"."` when both TEMP and TMPDIR were unset, making the
  scratch RELATIVE and INSIDE the matter — so the SystemExit guard never fired and the
  CLAUDE.md-injection leak the function exists to prevent proceeded silently. `gettempdir()`
  walks TMPDIR→TEMP→TMP→OS fallbacks and practically cannot come back unusable; SystemExit
  still guards `makedirs`/`chdir` failure. The panel's "wrong exception class" claim was
  REJECTED as documented (fail-closed by design; SystemExit is this codebase's idiom, see
  `legal-toolkit/CLAUDE.md`).
- **KeyMap failure prints move to stderr** (spark12cont MINOR). Address rule crash messages
  used to pollute `krokai check`'s stdout, which parsers scanned line-by-line. Still loud —
  the whole point of #356 — just on the honest stream. `suite_r77`'s pin captures stderr too.
- **`form_dump` sentinel imports are lazy** (grokbuild/spark/agy37flash MINOR — a run-chain
  eager cross-module import is a future-cycle magnet). Module-level `_STAMP_TXT`/`_STAMP_MD`
  moved into a `_stamp(kind)` helper; the `SENTINEL` import happens on first call and never
  reaches the module globals. Pinned in `suite_r77b`.
- **`quote_guard` reuses the display relpath** (cleanup, not a fix; the panel's L196 unguarded
  crash claim was REJECTED as unreachable). The message reuses `rel_disp` from the guarded
  block above; L196 no longer computes relpath independently.

### Notes carried but NOT code changes (documented, backlog)
- The three source-text pins in `suite_r77` (L3048 fetch, L3092 upgrade, L3179 quote_guard)
  grep source text instead of driving behavior. Deferred to backlog #361 — conversion needs a
  hook-subprocess harness setup and is best done as its own change.
- Two "EOF marker not found" stderr lines during selftest are pypdf noise on the F-E broken-PDF
  fixture — cosmetic; backlog to wrap in `contextlib.redirect_stderr`.
- `publish.yml` triggers PyPI publishing on tag `v*` via Trusted Publishing, and a PyPI version
  number can never be reused (even after yank) — the ship checklist push-main-then-tag order
  is now load-bearing, not stylistic.

### Fixed — exit codes a script can finally trust
- **`krokai review` reflects the QUOTATION audit in its exit code** (kimik3, lunapro). Both the
  full round and `--audit` discarded the audit rows: a reviewer's fabricated quotation printed a
  red table and exited 0 — invisible to every hook and CI job. A non-clean audited quotation now
  exits 5, distinct from 1 (a channel failed): transport and trust are different alarms.
- **`krokai check --strict-address`** (opt-in): the address layer's own doctrine — «NO_NEARBY_CITATION
  on something you file means do not award a green» — was prose with no mechanism. With the flag,
  a filed-tier quotation with no checkable address exits 5.
- **`krokai fix-pdfs` exits 1 when repairs failed** (lunapro), and says which files are still
  broken. An all-fail batch used to print "Nothing to fix." and exit 0.

### Fixed — silent losses
- **`krokai review` now loads `keys.env`** (orgemini37flash). The documented second-best home for
  a key was read by `krokai keys` — the command that only reports — and by nothing that dispatches.
- **Exhibit reconciliation reads PDF petitions** (spark12cont +3) and reports every petition file
  it could NOT read as a loud section instead of a silent zero — the mixed-folder case dropped
  every reference living only in the PDFs. `.docx` petitions no longer break words at run
  boundaries («Exh|ibit» — probe-proven, agy31pro), and table cells are still walked.
- **The DUPLICATE class was unreachable** (kimik3, grokbuild; probe-proven): the part-suffix
  regex matched the exhibit's own number («B-03 old.pdf» "has a part suffix" via `-03`), so
  `all(...)` held for every hyphenated ID. The suffix is now searched only AFTER the matched ID.
- **`scan_form_dir` no longer counts this toolkit's own output as forms** (goog37flash): it had
  no extension filter, so `I-485.forms.txt` registered as a second copy of the form. Both
  exhibit and form walkers now skip sentinel-stamped files, and `form-dump` stamps everything it
  writes — an unstamped dump inside a sources folder was the 0.6.x sidecar incident waiting to
  repeat.
- **The quote-guard hook reads `NotebookEdit`** (orglm53): the tool was in its list, but the
  hook read only `file_path` while the tool sends `notebook_path` — so notebook edits were
  never guarded. `new_source` is now also read.
- **`bank.candidates` keeps the LONGER quotation** (probe-proven): a full provision arriving
  after its own clause was silently swallowed by the symmetric containment dedup — the guard
  then never saw the quotation most worth checking.
- **OCR sanitize keeps every script** (qwen38max): the allowlist held ASCII plus one Cyrillic
  block, so `José`, Greek, Hebrew and CJK became spaces in the repaired text layer. Now
  keep-what-is-printable; controls and U+FFFD still fold to spaces. `EXTRACTOR_VERSION` bumped
  so cached extractions notice.
- **`.doc` refuses loudly** (grokbuild): binary Word decoded as UTF-8 soup — probe: 3 798
  characters from a 4 KB file — passed every floor and indexed. Now `MissingReader`, with
  conversion advice, and the corpus reports the file unreadable.
- **`read_docx` no longer doubles the body** (agy31pro, lunapro): the raw-XML pass re-read
  `document.xml` even when mammoth had already returned the body, tables included
  (probe-proven) — every phrase count over a .docx measured the reader, not the document. The
  XML pass now takes the body only when mammoth produced nothing; footnotes/headers stay.

### Fixed — misdiagnoses and rot
- **«Download it» is no longer said about a file already on disk** (orgrok420): when the cited
  address resolves to a file the corpus EXCLUDED — a bot wall saved as the chapter, a scan, an
  empty download — the NO_SOURCE_ON_DISK advice now names the file and the exclusion reason.
- **A broken pack rule is printed, not swallowed** (qwen38max, orglm53): `KeyMap.resolve`'s bare
  `except: continue` made a rule crash indistinguishable from a non-matching file.
- **`us-federal` addresses now know their titles** (lunapro): `26USC-1255` satisfied a key for
  8 U.S.C. § 1255 — the USC filename rule had lost the title the CFR rule always carried. Both
  shapes also gained a negative head guard: a file whose own head names a DIFFERENT title is
  rejected for that key.
- **The corpus PDF stub test uses the per-page rate** (lunapro): `no_text_layer` carried the
  41-page-scan lesson and nothing in the corpus path called it — long thin scans passed the
  document-wide floor exactly as documented against.
- **The tool-output sentinel is read from a 2000-character window** (agy37flash), and a new
  test enumerates every stamped writer in the package against that window.
- **`fetch` probes the whole refusable region for placeholder text** (grokbuild, lunapro) —
  4 000 of a possible 20 000 bytes left the tell-tale of most modern interstitials unread — and
  a trailing-slash URL takes its extension from Content-Type instead of minting `.gov` from the
  hostname (goog37flash; probe-proven), which had been re-opening the unstripped-markup defect
  this module documents for query strings.
- **A reused answers folder cannot resurrect last round's answers** (kimik3, codex, lunapro):
  `absorb_delegated` grades only files written by THIS dispatch and prints what it skipped.
  A failed `neutral_cwd` now REFUSES the round instead of dispatching CLI channels from the
  matter's own folder — the leak it prevents is confirmed, not hypothetical.
- **`krokai upgrade` refreshes hooks in every install layout** (agy37flash, goog36/37flash,
  orgemini37flash): the refresh spawned `-m krokai` from the matter's cwd, where a clone or
  copy layout has no `krokai` on `sys.path`. It now runs the package directory, which
  `__main__.py` supports in all four layouts. `find_harness` returns absolute paths — a
  relative one was checked in the launch directory and executed after the cwd had changed.
- **`review.py`'s dead twin of `find_harness`/`run_harness` deleted** — nothing imported it,
  which is precisely how a fork rots while looking authoritative. One home: `consult.py`.

## [0.10.0] - 2026-08-31

19-channel independent audit round (R76). Every fix below was reproduced by execution BEFORE it
was fixed and is pinned by a regression test in `suite_r76`.

### Fixed — false-green paths (the tool's own worst failure class)
- **The anchor-miss repair no longer launders dangerous verdicts.** `address.fold()` used to
  overwrite ANY verdict — including TRUNCATED_CONDITION — with VERIFIED the moment the text was
  even loosely contained in the cited file; a truncated quotation is a substring of the full
  provision by construction, so the repair blessed exactly what it should have flagged. Named
  independently by 12 of 17 reviewing channels. Now: the truncation and leading-negation
  questions are re-asked AT the cited file, the superseded-edition question is re-asked at the
  repaired path, a dangerous verdict upgrades only on EXACT containment, and the containment
  tier caps the outcome (exact→VERIFIED, dehyphenated→TYPESETTING, alphanumeric→PUNCTUATION).
- **The alphanumeric branch now asks the exact branch's questions at the located span.** An
  internal punctuation drift plus a stop-before-limiter came back PUNCTUATION (green); a cut
  leading «no» plus a drift came back PUNCTUATION; «no table» quoted from «not able» came back
  PUNCTUATION «spacing only». All three now come back loud (TRUNCATED_CONDITION /
  TRUNCATED_OPENING / OPERATOR). Genuine punctuation drift and intra-word hyphen variants
  («non-immigrant»/«nonimmigrant») stay green — pinned by controls.
- **A 10–24 character tail fragment is anchored, not waved through.** `ellipsis_parts` keeps
  fragments ≥10; the tail check declined under 25 — so a hidden «, unless …» after a
  21-character tail sailed to ASSEMBLED, green. The window the R56 enumeration never tried.
  A short tail is now checked in the files where the earlier fragments anchored.
- **A bare omitted digit is no longer excused as a welded footnote.** `FOOTNOTE_RE`'s citation
  group was optional, so dropping «90» from «within 90 days» never reached the digit→OPERATOR
  rule. The group is now mandatory; a real welded footnote number will surface loud.
- **Sentences verbatim in two DIFFERENT files are SPLICED, not SCATTERED.**
- **The superseded chain survives a third edition.** The registry keeps one entry per provision,
  so from the third edition on, the first edition silently left the superseded set and verified
  green. New intake entries carry the whole chain in `superseded_paths`.
- **Every CLI door now builds the corpus through `run.corpus_for`.** `krokai quote`,
  `review --audit` and `mutate --report` built a bare corpus — no sentinel, no superseded set —
  so sidecars indexed as law and SUPERSEDED_EDITION was unreachable from those commands.
- **The reader cache key includes `EXTRACTOR_VERSION`**, and a failed Type 3 repair is printed
  and never cached — broken extractions used to be served forever with no signal.

### Fixed — silent losses and misdiagnoses
- `citation_window` locates line-wrapped and markdown-formatted quotations through an
  alphanumeric-projection fallback; the miss used to be silent and turned the address layer off.
- The 🔴/🟡 NOT_FOUND classifier resolves the cited key through the keymap instead of searching
  the citation string in the corpus body — confirmed fabrications drifted into «probably a gap».
- `dump-forms` dedups by full path, not basename (a second `i-485.pdf` was silently skipped);
  collision-safe dump names; checked-checkbox spellings («[X]» vs «Yes») no longer count as
  cross-engine divergence; agreement is n/a over zero shared fields.
- Every directory walker reports unreadable directories (`os.walk` `onerror`) and sorts
  subdirectories for a deterministic corpus order.
- `reviewer` answer audit: sort order derives from `verdicts.ORDER` (four verdicts used to rank
  below VERIFIED); the harness's own round artifacts (ANALYTICS.md and friends) are no longer
  graded as reviewers' answers.
- `library.orphans` derives its extensions from `corpus.DEFAULT_EXT` (`.docx` was invisible) and
  honours `skip_dirs`; `krokai close` passes them.
- `intake` removes an ALREADY-HAVE duplicate from the inbox instead of re-announcing it forever;
  a tail-ellipsis banked quotation present in a new edition is no longer reported lost.

### Added
- `verdicts.SIX_CAUSES` — the six causes of a false NOT_FOUND, previously pointed at by three
  places and existing nowhere.
- Bare section references («Section 245.2(a)», «§ 1255(k)») recognised as neighbour citations
  in the base pack — previously invisible, so a NOT_FOUND beside one was misclassified
  «evidentiary».
- SCATTERED renders a non-blank mark, and the summary table prints each verdict's mark.
- Matter template: name every new file and folder in Latin (`A-Za-z0-9._-`) — non-ASCII names
  break the scripts around a matter in quiet ways.

## [0.9.3] - 2026-08-22

### Added
- **FRAGMENTS verdict** — a new 16th verdict for quotations where large shingles (>=8 words)
  exist verbatim in the corpus but the full quotation does not. Sits between ELLIPSIS_HIDES and
  NOT_FOUND in severity order. Prevents a public accusation of fabrication when the real cause is
  an outdated edition, a corpus gap, or a silent splice. Ported from AOS verify_batch.py R66-O4.

### Fixed
- **Tail-ellipsis anchoring** (AOS R71, v2.8.5): `tail_elision_hides` now restricts the search
  to files where earlier fragments were found. Without this, a short last fragment like "the
  Secretary may" could match in an unrelated statute, producing a false ELLIPSIS_HIDES. Proven by
  probe and confirmed by a 12-channel panel (grok420 + agy37flash found the scenario independently).
- **Ellipsis-alnum guard** (AOS R66-D4): an ellipsis quotation no longer enters the alphanumeric
  branch, where `alnum()` would concatenate "A ... B" into "AB" and falsely report PUNCTUATION —
  a green verdict on a quotation that silently skipped text. Panel finding, 5/11 rated HIGH.
- `truncated_condition` gains a `restrict_to` parameter for the anchoring fix above.

## [0.9.2] - 2026-08-22

### Added
- **Form field dumper** (`krokai/form_dump.py`, `krokai dump-forms`): extracts filled AcroForm
  field values from USCIS PDF forms with dual-engine cross-verification.
  - Dual engine: fitz (PyMuPDF) for coordinate-sorted reading order, pypdf for independent
    verification. Either engine works alone; both together produce a cross-check report.
  - G-1450 exclusion: credit-card authorisation forms are skipped by default (cardholder data).
  - Cross-engine agreement report (`cross-check.md`) with per-form divergence counts.
  - Multi-copy field diff (`i485-diff.md`) when two or more copies of the same form are found.
  - Machine-readable manifest (`manifest.json`) for downstream tooling.
  - `[BLANK]` markers on empty fields — the absence of an answer in a USCIS form is itself
    a statement.
  - Tested on real AOS filing package: 17 forms, 5 G-1450s excluded, 0 errors, 99.1-100%
    cross-engine agreement.

## [0.9.1] - 2026-08-22

### Added
- **Exhibit / form cross-checker** (`krokai/exhibit_check.py`): verifies that exhibits and forms
  referenced in petition documents actually exist as files on disk, and flags orphan files that
  no petition mentions. Designed for pre-print review of immigration filing packages.
  - `ids_in_text(text)` — extract exhibit IDs from document text, with guards against
    A-numbers, receipt numbers, and form codes that look like exhibit IDs.
  - `forms_in_text(text)` — extract form IDs (I-485, G-1450, ETA-9089, etc.).
  - `scan_exhibit_dir(root)` / `scan_form_dir(root)` — recursive file scanners.
  - `reconcile(petition_paths, exhibit_dirs, form_dirs)` — the full cross-check, producing
    a structured report with four verdict classes: CITED-NO-FILE, FILE-NO-CITE, DUPLICATE,
    and form-level equivalents.
- New CLI command: `krokai check-exhibits --petition <paths> --exhibits <dirs> [--forms <dirs>]`.
  Reads petition documents (.md, .txt, .docx), scans exhibit and form directories, reports
  mismatches. Exits 1 when any cited exhibit or form is missing.

## [0.9.0] - 2026-08-22

### Added
- **PDF repair pipeline** (`krokai/repair.py`): detect and fix PDFs with broken PScript5 / Type 3
  text layers — the glyph-substitution cipher that makes text extraction return control characters.
  - `is_broken_type3(path)` — lightweight detection (pymupdf only).
  - `scan_broken_pdfs(directory)` — recursive scanner.
  - `fix_broken_pdf(src, dest)` — renders at 300 DPI, runs RapidOCR (PP-OCRv6), overlays invisible
    TrueType text layer. Cross-platform font discovery (Windows/macOS/Linux).
  - `fix_batch(directory, output_dir)` — batch repair with progress callback.
- Three new CLI commands: `krokai scan-pdfs`, `krokai fix-pdf`, `krokai fix-pdfs`.
- Auto-repair in `read_pdf()`: when both extraction engines return garbage and the PDF is a broken
  Type 3 document, the repair pipeline runs transparently (if rapidocr is installed).
- `engines_available()` now reports RapidOCR presence.
- New `[ocr]` install extra: `pip install "krokai[ocr]"` installs rapidocr + onnxruntime + numpy.

## [0.8.7] - 2026-08-19

**A review panel called the silent 25-character floor a real defect. It is unreachable, and the
one reviewer who said what would change its mind is why we know.**

`tail_elision_hides` declines to examine a quotation's tail when the fragment before the final
ellipsis is under 25 characters, and returns the same `None, None, None` it returns for "checked,
nothing hidden". Put to an eleven-channel review panel, every channel that answered called it a
real defect — a tool whose output decides whether a filing's quotations are safe must not report
*could not check* as *checked, clean*. Three of them (`grokbuild`, `spark12cont`, `mimo25pro`)
additionally argued **against** a fourth verdict state and for a counted disclosure on the
existing one, which is what the sibling path forty lines below already does. A disclosure was
written on the strength of that.

Then the shapes were enumerated and run against a corpus containing all of them:

| quotation shape | verdict | tail unexamined? |
|---|---|---|
| single fragment, long, tail hides a limiter | `ELLIPSIS_HIDES` | no |
| single fragment, long, tail hides nothing | `ELLIPSIS_HIDES` | no |
| single fragment, **short (<25)** | `NOT_FOUND` | — quotation not locatable |
| multi fragment, **last fragment short** | `OPERATOR` | — short fragment dropped upstream |
| multi fragment, last fragment long | `ELLIPSIS_HIDES` | no |
| no trailing ellipsis | `VERIFIED` | n/a |

**Zero shapes reach a clean verdict with an unexamined tail.** `ellipsis_parts` already discards
sub-floor fragments *before* `tail_elision_hides` reads `parts[-1]`, so the value is short only
when the whole quotation is one short fragment — and a quotation that short cannot be located, so
it comes back `NOT_FOUND`, which is loud.

`agy37flash` called this exactly, in its own *what would change my conclusion*: **"If `verify.py`
has an upstream pre-filter that guarantees `parts[-1]` is always ≥ 25 characters, the branch would
be dead code rather than an active defect."** It does. That single sentence was worth more than
the four verdicts that agreed with each other, and it is the reason a reviewer is asked what would
change its mind rather than only what it concludes.

So **no disclosure ships** — a guard that cannot fire is decoration with a green tick, a defect
this project has named repeatedly. What ships instead is `tail_short_enough_to_decline` plus an
assertion that pins the finding: if a future change to `ellipsis_parts` lets a short tail through
to a clean verdict, the suite goes red and the panel's finding becomes live. The assertion carries
its own positive control, because "no clean verdict over an unexamined tail" is trivially satisfied
by a predicate that never fires.

**Not disproved — unreachable on every shape tried.** Six synthetic shapes are not a filing; the
population that settles it is the 384 unread tail-ellipsis quotations from real material.

## [0.8.6] - 2026-08-19

**A scanner tested only on the tree it ships with has been tested on one sample. 0.8.5's new
detector called correct code a defect, and the suite that proves it works was green throughout.**

`suite_write_only_accumulator` shipped yesterday with a positive control, a negative control and a
coverage assertion — and it was still wrong for anybody but us. Run against a foreign codebase
(this project's own review harness, ~40 000 lines) it flagged:

```python
def record_refusal(msg, hard, soft):     # hard/soft: filled here, read by the CALLER
    if is_soft(msg):
        soft.append(msg[len(SOFT):])
    else:
        hard.append(msg)
```

Two names appended to and never read — *inside this file, under these names*. The nine call sites
pass `warn`, `note` and `fail`, and read them there. The helper is correct; the detector was not.

The reason 0.8.5's controls did not catch it is worth stating plainly: **krokai contains no helper
of that shape**, so the in-tree scan was green by accident of sample, not by correctness. A
detector's controls test the detector against the cases its author thought of; only a foreign
codebase tests it against the cases they did not.

- **Fixed.** A name bound as a parameter of any enclosing function is excluded. The exclusion is
  lexical and deliberately generous — it can miss a module-level accumulator that happens to share
  a name with some parameter elsewhere in the file. That trade is chosen knowingly: **a false
  positive in a safety gate is worse than a miss**, because it teaches the reader to wave the check
  through, and that disables the whole class — including the real `NEIGHBOUR_SKIPS` this suite
  exists to catch.
- **Two permanent cases added.** The 0.8.5 false positive, verbatim in shape; and — in the same
  file as a real defect — proof that the new exemption did **not** blunt the detector. A fix that
  silences a check passes every test that only asks for silence.

Nothing else changed. 488 self-tests (486 + these two).

## [0.8.5] - 2026-08-19

**A list that is only ever appended to is a silent drop wearing a variable name. Found in my own
code, by the project I had just sent a patch to, one day after I wrote the rule it breaks.**

The sister project's round 49 reviewed a patch written for it here, and found:

```python
NEIGHBOUR_SKIPS = []      # (файл, сколько блоков вырезано) — печатается в конце прогона
```

Declared with that comment. Appended to in exactly one place. **Read in none.** 104 rows vanished
from a report without a word — in code whose entire purpose was to stop a silent drop. The comment
was an assertion by its author about a program that never did it.

Same shape as 0.8.3's `tail_elision_hides` justification: *a sentence about control flow that was
never executed.* The difference is that this one is mechanically detectable, so it need not be
remembered. `suite_write_only_accumulator` walks the package with `ast` and fails on any name that
is `append`/`add`/`extend`/`update`-ed and never loaded back.

The suite carries a **positive control**, because that is what decides whether it is a measurement
or a decoration: a known-bad snippet must come back red in the same run, and a `scanned >= 8`
coverage assertion proves the walk actually opened the package. Verified independently by
neutralising the sister project's repair on the live file — the detector went red on the version
that provably had the defect and stayed green on the repaired one.

No behaviour change. `krokai` itself was already clean of this class; the point is that "clean" is
now a result rather than an opinion.

## [0.8.4] - 2026-08-19

**The 0.8.3 repair recognised two spellings of an ellipsis and missed the one legal citation
actually prescribes. Found by the panel that reviewed 0.8.3, confirmed by execution the same hour.**

The Bluebook (rule 5.3) marks an omission with three periods **separated by spaces**: `. . .`.
Three separate places in this codebase each spelled "an ellipsis" for themselves, and all three
wrote `...` or `…`:

| where | what it said |
|---|---|
| `ellipsis_parts` | `re.split(r"\.\.\.\|…", q)` |
| `truncation_anywhere` | `quote_n.rstrip().endswith(("...", "…"))` |
| `check()`'s ellipsis branch | `if ("..." in n or "…" in quote)` |

The consequence was not silence — it was the opposite, and worse. A quotation ending `. . .` fell
past the ellipsis machinery entirely and came back **`TRUNCATED_CONDITION`**: *"you cut this off
silently."* That is the exact false accusation against honest citation practice that 0.8.2 was
written to remove, still live one release later for the one dialect that matters most in law.

Measured on a real filing: **80 quotations** use the spaced form. They were invisible both to the
0.8.3 measurement (so the 1 118 population was a count about a dialect) and to the repair.

`ELLIPSIS_RE` is now defined once in `normalize.py` and imported by everything that asks the
question. `\.\s?\.\s?\.` allows **at most one space** between periods, so `U.S.`, `see id. at 12`
and `decided in 1990. J. Smith wrote` cannot match — letters sit between their periods. Four
negative controls assert that on real citation shapes rather than on the argument.

The general lesson, which is the round's: **a question about a CONCEPT, answered by listing two of
its spellings.** Every defect in the 0.8.x series has that shape — a guard on one branch of six, a
gap computed between fragments but not at the tail, an exhibit id matched by shape rather than
position. Naming the concept once and referring to it is the repair in each case.

## [0.8.3] - 2026-08-19

**The sentence 0.8.2 used to justify itself was not true of the code, and the hole it left is the
one an immigration filing actually has: the elision at the END of a quotation.**

0.8.2 said a disclosed elision "belongs to the ellipsis machinery below, which already asks what
was hidden". `check()` enters that machinery only when `len(parts) > 1`, and a quotation that
merely *ends* with an ellipsis splits into **one** fragment. It never arrived. It fell through to
`PUNCTUATION` — green — with the detail line **«our quotation adds `.`»**, which is the exact
confident-wrong-answer defect 0.8.1 was written to remove, reintroduced one release later by the
comment that claimed to have handled it. A statement about control flow, written in prose, never
executed.

Underneath it, a defect older than either release: `Corpus.gaps` computes
`for k in range(len(parts) - 1)` — the spans **between** fragments. A tail is not between anything,
so the span a trailing ellipsis hides was never handed to `NARROWER_RE` at all, in any code path.
In legal drafting the proviso is at the end of the sentence — `", provided that"`, `", unless"`,
`", except that"`, `" subject to"` — so the single elision position the tool did not examine is the
position where the limiter almost always is.

One variable, same hidden words, same source:

| where the ellipsis sits | verdict before |
|---|---|
| in the middle | `ELLIPSIS_HIDES` — loud, correct |
| **at the end** | **`PUNCTUATION` — green** |

`tail_elision_hides()` asks the existing two-signal `truncated_condition` about the last fragment,
and returns `ELLIPSIS_HIDES` — not `TRUNCATED_CONDITION`, because the drafter *did* disclose, and
not silence, because what was disclosed still narrows the rule. Both findings survive: 0.8.2's
panel was right about the name, 0.8.3 is right about the colour.

**Measured on a real filing before it was believed.** Of 1 118 quotations that end in an ellipsis:
552 were already loud, 539 stay green, **26 turn loud (2.3%)**. All 26 read by eye, all 26 hide a
real carve-out — `"employee means an individual…"` hiding *"but does not mean independent
contractors"*; `"No appeal lies from the denial…"` hiding *"but the applicant retains the right to
renew"*; `"Applications that are rejected and returned…"` hiding *"do not retain a filing date"*.

A 27th alarm was a false one and produced the only threshold here: its last fragment was
`«(I) In general»`, fourteen characters, a heading that occurs throughout the U.S. Code — so the
locator matched a different statute and reported that one's continuation. The 25-character floor is
not invented for this check; `ellipsis_parts` already uses 25 for *"this fragment proves something
on its own"*. It removes exactly that alarm and no other.

`suite_r51_tail_elision` locks it with two positive and three negative controls, and one of the
positives asserts the **detail line** rather than the verdict — because the regression was never
only about the colour, it was about telling the reader a confident wrong thing.

## [0.8.2] - 2026-08-19

**The fix in 0.8.1 shouted at honest citation practice. The review panel that reviewed the fix
found it, 7 channels of 13 converging on the same hole, and it reproduced on the first try.**

`truncation_anywhere` strips trailing punctuation so it can re-locate an exact span. That strip
also ate a trailing **ellipsis** — and an ellipsis is the drafter *disclosing* the elision. So
`«…within 180 days of the qualifying event…»` came back `TRUNCATED_CONDITION`, exactly as loudly as
a silent truncation of the same sentence.

That is the failure mode 0.8.1's own changelog warned about — "a false alarm in a safety gate
teaches the reader to click past it" — introduced by the very change that quoted the warning. The
distinction the verdict exists to draw is *disclosed* versus *silent*, and the first version erased
it.

A disclosed elision is now handed back to the ellipsis machinery, which already asks what the
elision hid (`NARROWER_RE`) instead of assuming. `NEG-3` covers both spellings, `...` and `…`.

Sequence worth recording, because it is the argument for running the panel at all: the fix was
built with controls, proven to bite, shipped — and a hole in it was still found by outside readers
within the hour. Suite: 467/467.

## [0.8.1] - 2026-08-19

**A green verdict could be bought with one character. The truncation guard covered one branch of
six, and adding a full stop to a truncated quotation moved it from the loudest verdict to a
cosmetic one.**

`truncated_condition` needs an exact substring hit, so it could only ever run on the exact-match
branch — and it was called there, once, together with `leading_cut` and `wrong_speaker`.
`_check_inner` has 20 returns, 8 of them green, and **6 of those 8 returned without consulting any
guard**. That is not a guard on the verdict; it is a guard on one branch.

Measured with one distortion — a sentence cut off before its proviso — presented three ways. The
meaning is identical every time; only the surface differs:

| what the drafter pasted | before | after |
|---|---|---|
| the quotation as-is | `TRUNCATED_CONDITION` | `TRUNCATED_CONDITION` |
| the same + a trailing full stop | **`PUNCTUATION`** | `TRUNCATED_CONDITION` |
| the same + a line-break hyphen | **`PUNCTUATION`** | `TRUNCATED_CONDITION` |

The mechanism: `alnum` drops *all* punctuation, so the alphanumeric index cannot tell "the same
words with a comma moved" from "a **prefix** of the words, stopped before the proviso" — both are
substrings of the same haystack. Ending a quotation with a full stop is the ordinary thing to do, so
the laundering needed no ill intent and left no trace.

Worse than silence: `_punctuation_detail` then printed ``our quotation adds `.` `` — a precise,
confident explanation of the *wrong difference*, which is exactly what makes a reader stop looking.

**Fixed** by `truncation_anywhere()`, which asks the existing question on the projections that
produced the match (strip the trailing punctuation the quoter added, heal a line-break hyphen,
retry). It is called before `PUNCTUATION`, before `TYPESETTING`, and on the shingle path's green
exit. No new detector and no new class of alarm — the same alarm, on the branches that skipped it.

**The regression lock is the part worth copying.** The existing suite passed *before* this fix and
after it: every truncation case it owned was written without trailing punctuation, so it could not
fail on the bug. `suite_r50_no_green_without_guard` states the bug in the shape it had — three
positive controls and, deliberately, **two negative controls** asserting that a complete quotation
with an added full stop, and a genuine punctuation drift, both stay green. Turning every near-miss
red would pass the positives and produce a worse tool, because a false alarm in a safety gate
teaches the reader to click past it. Proven to bite: with the helper neutralised, 2 of the 5 go red
and the other 3 stay green.

Found while auditing a sibling instrument on a live filing, which has the identical shape. Measured
there over 14 902 quotations: 3 939 green verdicts, of which **1 960 were reached by a branch that
never consulted a guard**, and 20 sit on a source that demonstrably continues with a limiter. The
20 is a floor, not a total — it counts only cases where an exact span could be re-located.

**Known and NOT changed.** A quotation of a whole sentence whose *next* sentence is the carve-out
still returns `VERIFIED`. Quoting the first sentence is verbatim and complete, and it is also a
common way a rule gets misrepresented. Flagging it needs a false-alarm rate measured on real
material first, so it is recorded rather than half-fixed.

## [0.8.0] - 2026-08-10

**One subcommand updates any install. Four extractor misses closed, one verifier trap closed.**

The subcommand `krokai upgrade` detects whether this install lives under `site-packages` (pip),
in a git clone, or a copied folder — and runs the right tool for each. On success it re-runs
`install-hooks` in the current matter so `settings.json` points at the freshly downloaded
scripts, and prints the top of this file so the reader knows what changed. `--dry-run` reports
what it WOULD run without touching anything. It never mutates a settings file for a matter it
cannot find (a `casefile.json` up the tree), and it never repairs a state it does not
understand — a git clone with local commits refuses `--ff-only` and says so.

The assistant-facing brief is updated: `INSTALL-FOR-AI.md` now has an "Updating an existing
install" section that documents the find-the-install chain (`pip show krokai` → the matter's
own `settings.json` → common paths → ask), what `upgrade` prints, and what the assistant
should REPORT at the end. The point of naming this in an assistant brief rather than a human
one is the same as everything else in that file: the failure mode "updated successfully" is
what the shipping toolkit exists to prevent one level down, and the update path does not get
to make the same mistake.

### Extractor: four measured misses closed, back-ported from the source project's hooks

Each was execution-verified in the source project; every one lands as a new self-test here, so
the guard cannot silently regress.

- **Multi-line blockquote paragraph.** A norm wrapped at fewer than 55 characters per line
  yielded ZERO candidates: measured on a four-line source, four lines, no matches. The new
  `_BLOCKQ_PARA_RE` joins consecutive `>` lines before the length gate. The paragraph pass
  runs first, so the single-line pass and the inline-quote pass are dedup'd against it.
- **Indented blockquote.** A blockquote inside a list (`   > ...`) was invisible; the regex
  anchored on `^>` at column zero only. Measured in the source project's own queue file: 77
  indented blockquotes, 39 of them inside the file the queue hook writes. The guard was blind
  to nearly half of its own history.
- **Line-wrapped straight quote.** A single `\n` inside `"…"` terminated the extraction; a
  paragraph break should terminate, a soft wrap should not. Execution proof: the same
  quotation, one line vs wrapped, previously exited 2 vs 0 through `quote_guard`.
- **Curly single quotes as delimiters.** `‘…’` produced zero candidates. ASCII `'` remains
  deliberately not a delimiter — it would match `student's` and manufacture a false quotation
  out of prose. The negative control is a self-test.

### Verifier: `word_diff` no longer promotes a stripped citation token to OPERATOR when it is an alignment artifact

`_STRIP` includes `(` and `)`, so `(b)(16)(i)` reaches `word_diff` as `b)(16)(i` — every
character is still correct, but the digit rule would then promote it to OPERATOR by shape.
The new `_CITE_TOKEN_RE` recognises the citation shape (whole or paren-stripped, always
requiring an internal `)(` structure) and the guard excludes a cite-shaped token from
OPERATOR only when the SAME token exists on the OTHER side — an alignment artifact, not a
real cite change. A real pincite change like `(b)(16)(i)` → `(b)(16)(ii)` still fires
OPERATOR, because the two tokens are not identical. Codex + Spark 11 + Spark 12 named the
earlier blanket guard as a regression (it demoted real pincite edits to ALTERED); this design
survives both tests and is locked in with self-tests, including counter-tests that
non-citation labels like `v1→v2`, `x64→x86`, `a1→a2`, `file1→file2` also stay OPERATOR.

`_STRIP` also gained the smart-quote set `«»‘’“”`, so a quote at a smart-quoted word boundary
strips cleanly rather than reaching the diff as an extra token.

### `krokai upgrade` — layout detection hardened

Panel-driven fixes to `upgrade.py`:

- **Editable installs are detected via PEP 610 `direct_url.json`** (the authoritative signal),
  not by looking for `site-packages` in the module path. An editable install (`pip install
  -e .`) resolves `krokai.__file__` to the source dir, not `site-packages` — the old check
  would have misdetected it as `git` and pulled the developer's own tree.
- **`site-packages` / `dist-packages` is now a path-COMPONENT check**, not a substring, so a
  folder called `my-site-packages-project` does not misdetect as pip.
- **`git` layout requires the `origin` remote to name `krokai-law`** before `git pull` runs.
  A copied krokai folder placed inside an unrelated user repo (Spark 11's dangerous case) now
  falls through to `copy` layout instead of `git pull`-ing the user's own tree.
- **`.git` FILE (git worktree / submodule) is recognised** alongside `.git` directory (Codex).
- **`git pull --ff-only` gets a preflight**: `git status --porcelain` + `git rev-list
  --left-right --count HEAD...@{u}` tell the user what specifically is wrong (dirty tree,
  local commits, diverged history) before touching the network. The bare git error is not
  the UX for an AI-assisted installer.
- **PEP 668 externally-managed** is handled: pip's non-zero exit prints the two safe options
  (`--user`, or a virtual environment) rather than a raw error.
- **`_refresh_hooks` runs in a fresh subprocess** via `sys.executable -m krokai install-hooks`
  so post-update hook logic runs from the NEWLY downloaded code, not the stale 0.x objects
  still cached in `sys.modules` from before the update. For 0.7.7→0.8.0 the shape is
  unchanged so it did not matter; for the first release that renames a hook or changes the
  settings shape it would have silently written a stale `settings.json`. Named by Codex +
  Spark 11 + Spark 12 + agy 36flash.

### Assistant brief: `INSTALL-FOR-AI.md#updating-an-existing-install`

The find-the-install ladder now leads with **PATH** (`command -v krokai` / `Get-Command
krokai`), then `pipx list`, `uv tool list`, `pip show`, the matter's `settings.json`, common
paths, ask. `pipx` and `uv tool` install isolated venvs that `pip show` in the outer
interpreter cannot see; the console-script entry point makes PATH the fastest and most
reliable rung. Missing PATH-first was Codex + Spark 11 + Spark 12 finding.

### Self-test: 427 → **460**

Every new capability and every panel finding lands as a new test.

- `suite_bank`: 5 extractor cases + 1 negative control (ASCII apostrophe is not a delimiter).
- `suite_word_diff`: 2 cite-guard cases + 4 non-citation label counter-tests
  (`v1→v2`, `x64→x86`, `a1→a2`, `file1→file2` all still fire OPERATOR).
- `suite_upgrade` (NEW): 17 tests covering `detect_layout` shape, `_editable_source_dir`,
  `_has_git_meta` for both directory and worktree file forms, `_remote_names_krokai`
  negative case, `_top_changelog_from_text` extraction and boundary, cite-regex control set,
  and an out-of-process `krokai upgrade --dry-run` smoke that asserts the report signature
  and that the word "successfully" never appears.

The clone suite runs 460/460; the `installed` CI job runs the same suite on the wheel and
skips 3 repo-hygiene suites that only make sense in a checkout.

## [0.7.7] - 2026-08-07

**A bare `pip install krokai` read a PDF as "" and reported the document as checked.**

0.7.6 shipped with `dependencies = []`, on the reasoning that every third-party import here already
sits in a `try/except` with a working degraded path, so a hard requirement would break exactly the
locked-down machines this tool is aimed at. The reasoning about *installability* was right. The
conclusion that it was therefore safe was wrong, and two independent external reviewers said so in
the same round.

Measured on the published 0.7.6 wheel in an empty virtualenv, before the fix:

    read_pdf(sample.pdf)   -> ''
    read_docx(sample.docx) -> ''
    read_any(sample.pdf)   -> ''

No error. No warning. The checker then saw an empty document and reported zero quotations found,
which is indistinguishable from a clean bill of health. **That is the same shape as the packs
defect fixed in 0.7.5, one layer up: a tool that succeeds at nothing is worse than one that fails,
because nobody investigates a clean report.** In a product whose entire premise is "a grounded
citation does not prove the quote is real", shipping a silent no-op is the worst available bug.

The cause was `except Exception`, which swallows `ImportError` next to a corrupt file. The
distinction is now drawn at the import rather than at the result, because an empty text layer is a
real and common answer - a scanned statute genuinely reads as "" - and must not become an error.

- New `krokai.readers.MissingReader`, raised when a file's FORMAT needs an engine that is absent.
  The message says what did NOT happen ("nothing was examined", not "nothing was found") and names
  the exact command: `pip install "krokai[pdf]"`.
- Six regression tests, including the control that matters: with the engines present, an unreadable
  PDF must still return "" and must NOT raise, or every scanned statute in a corpus becomes a crash.

`dependencies = []` stays. Optional was never the problem; silent was.

## [0.7.6] - 2026-08-07

**The git tag did not point at the commit PyPI actually published, in a project about provenance.**

0.7.5 went out mid-sequence: the tag was pushed, the publish workflow uploaded, and only then did
the self-test catch that the new CHANGELOG heading used `## 0.7.5` while the version-agreement
check reads the Keep a Changelog form `^## \[([0-9][^\]]*)\]`. The heading was fixed and the tag
moved - but a PyPI version can never be re-uploaded, so the second publish run returned
`400 Bad Request` and the artefact in the index stayed on the earlier commit.

The difference was exactly one line, in a changelog heading, verified with
`git diff --stat 26dda3d de3dd45`. Nothing about the code differed. It would have been reasonable
to leave it.

It is fixed anyway, because "the tag names something other than what shipped" is the precise
failure this toolkit exists to catch one level down, and a rule you suspend for yourself when the
discrepancy is small is not a rule. 0.7.6 is 0.7.5 plus the heading, published from the commit its
tag names.

Worth keeping: PyPI's own Sigstore attestation binds the upload to a commit, so the ground truth
was public and immutable the whole time regardless of what the git tag claimed.

## [0.7.5] - 2026-08-07

**`pip install krokai` would have installed a tool that verifies nothing, and said nothing.**

Four call sites found this package's shipped data by walking one level up out of the package
directory - correct for a clone, where `krokai/` and `packs/` are siblings, and wrong the moment
pip is involved, because `site-packages/krokai/..` is `site-packages`:

| file | what it looked for | what it found once installed |
|---|---|---|
| `citations.py` | `<pkg>/../packs` | nothing. `available_packs()` returns `[]`, no error |
| `cli.py` | `<pkg>/../templates` | nothing |
| `install.py` | `<pkg>/../hooks` | nothing. `krokai install` refused to run |
| `consult.py` | `<pkg>/../channels.json` | nothing. `krokai review` raised SystemExit |

The first row is the dangerous one: no exception, no warning. The tool would have started, run,
printed a clean report, and checked zero citations.

None of it was visible from a checkout, which is the one layout where the bug cannot occur. The
suite passed 421/421 throughout.

- `krokai/_datadir.py` searches inside the package first, beside it second. Both layouts work, and
  the documented "copy the folder and run it" install is unchanged.
- Packaging is hatchling, not setuptools, because only `force-include` can map a directory that
  lives outside the package into the wheel. The repository layout does not move.
- `selftest.py` imported the hooks as a top-level `hooks` module, which needs the repo root on
  `sys.path`. Installed, it died at test 400 of 421.
- Three suites scan the source TREE. From `site-packages` they scanned pip's own vendored code and
  reported six LABELLED_SECRET findings in `pip/_internal/network/auth.py`. They now skip when this
  is not a checkout, and say so out loud - a test that quietly vanishes reads as one that passed.

Verified in both arms: installed wheel 397/397 with 24 hygiene tests skipped aloud, checkout
421/421 unchanged. 397 + 24 = 421.

CI gained an `installed` job that builds the wheel, installs it elsewhere and runs it from an
unrelated directory, plus `actionlint`.

First release on PyPI, published by Trusted Publishing. No API token exists in this repository.

## [0.7.4] — 2026-08-05

**Four findings from the round-21 review, adjudicated by execution. The worst one was caused by the
fix in 0.7.1.**

Three channels reviewed 0.7.0 independently — a fourth timed out — and converged on the same
places. Where they converged the claim was still re-derived here against the shipped code, and one
of their shared claims was already fixed and is recorded as refuted.

**A dated-edition marker bought an official stamp on any host.** The snapshot list holds path and
query fragments — `/annual/`, `/historical/`, `?date=` — and `classify_url` matched them as
substrings of the whole URL, ahead of every host test. So `https://evil.com/historical/report.xml`
classified as `snapshot`, whose label is **OFFICIAL BUT DATED**; `krokai fetch` downloaded it
without `--allow-unknown-source`, and `intake` wrote that phrase into the human-facing library
index. Measured: **5 of 5 hostile URLs** took the label. This is the second half of the substring
bug fixed in 0.4.0 — that round replaced the test on the `primary` branch and left the branches
either side of it, including the one that runs *first*, matching substrings. A pattern that names a
host now vouches for itself; one that names no host is a qualifier and applies only to a host
already vouched. All nine legitimate shapes still classify as before.

**A single line of scraped boilerplate deleted a whole statute from the corpus.** 0.7.1 moved the
placeholder test out of the length branch so a 900-character bot wall would be caught — correct —
and left tier 1 firing at *every* length. Measured: 9 920 characters of 8 U.S.C. 1255 plus one
footer reading `Please enable JavaScript to use this site` excluded the entire document, so every
correct quotation of it would return `NOT_FOUND`, which is this tool's accusation that the drafter
invented it. A scraped `.gov` page keeping a noscript footer is the ordinary case. A tier-1 string
now fires anywhere in a document small enough to *be* an error page, and above that size needs a
second, distinct tier-1 string. The whole existing suite passed throughout, because every control
in it was short.

**Sentences of 25 characters or fewer were invisible to the revision diff** — `Section 4 is
repealed.` is 22. An operative sentence is short *because* it is operative. The floor existed only
to drop fragments left by splitting on the stop inside `U.S.C.`, so a fragment is now identified by
what it is — no internal whitespace — rather than by being short.

**A relocated sentence was reported as no change at all.** Set comparison cannot see order, so
moving a conditioning sentence into another subsection gave `0 gone, 0 added, 100 % unchanged` — and
the bank check agreed, because the words really are still somewhere in the file. `revision_diff`
now also returns `moved`, and the report says what it means. The set comparison is kept: it is what
stops a chunk-boundary shift being reported as a deletion.

Also: `you do not have permission to view` is server language too, and sat in the gap between the
two placeholder tiers. The unwrap window went 3 → 5 — the class was real, every worked example
offered for it was a wrap no editor produces, and the cost was **measured** at 804 documents /
8.3 MB of ordinary prose: 1 finding at every width from 2 to 6, no new kinds. The width moved to
module level first, because the attempt to measure it through a local returned an identical 0 at
every width, which is what a disconnected knob looks like rather than what a safe change looks
like.

Self-test 401 → **421**. Refuted against the shipped tree: *"a long error page is indexed as law"*,
which all three channels reported and 0.7.1 had already fixed.

🔴 Not re-measured: the eCFR figures in 0.7.0's notes (57 gone / 64 new / 89.1 % unchanged) were
taken with the 25-character floor and no longer describe this code. eCFR's versioner API returned
503 on the retry, so they are marked stale rather than replaced with a guess.

## [0.7.3] — 2026-08-05

**The revision diff compared raw extractor output, so rendering was graded as a change in the law.**

Named independently by two review channels, which is the whole reason to ask more than one.
`read_any` output carries line wrapping, smart quotes, non-breaking spaces and unescaped entities,
and two extractions of the *same* provision differ in every one of them — so a re-download with no
legal change produced a wall of gone/added pairs, and the revision report, whose entire job is to be
believed, cried wolf.

This package already holds the doctrine: normalisation may change whitespace, hyphenation and
typography, and may never change letters, digits or word order. The revision detector was the one
place not applying it.

Measured after the fix: a rendering-only difference (line wraps, non-breaking spaces) is **0 gone,
0 added, 100 % unchanged**, while a real one-word edit — `shall prescribe` to `may prescribe` — is
still caught.

## [0.7.2] — 2026-08-05

**The review round on 0.7.1, and it found that the release's marquee feature defeated itself.**
Six findings, every one reproduced by execution before it was believed.

### 🔴🔴🔴 A quotation of superseded law came back `VERIFIED`

`intake` keeps both editions after a revision — deliberately, because a quotation taken from the
older one *was* a correct quotation of the law in force at the time. But both stayed in the sources
directory and **both were indexed**, so the superseded text answered as current law with a green
tick.

The module's own docstring asserted the opposite: *"a quotation taken from last year's edition will
not be found in this year's — which this tool reports as `NOT_FOUND`"*. Measured: it **is** found, in
the wrong edition, silently. **The revision machinery created the condition it exists to detect and
then suppressed its own alarm.** For a filing, "verified against a real file on disk" and "verified
against the text in force" had become indistinguishable.

Fixed with a verdict rather than by hiding the file: **`SUPERSEDED_EDITION`**, in `DANGEROUS`,
reachable only when the law register knows a newer edition of the same provision exists. It is
emphatically not an accusation of fabrication and its meaning says so — what is undecided is which
edition the filing should cite. `check()` applies it, not the report, because a check that runs
outside the path it protects is decorative: the hooks and the reviewer-answer audit call `check()`
directly and would otherwise have kept grading superseded law clean.

### 🔴🔴 The placeholder test could not fire above 200 characters

`looks_like_placeholder` documents tier 1 as firing "wherever they appear". The call site put it
inside the `< MIN_TEXT_LAYER` branch, so it could only ever fire in a file under 200 characters —
while a real bot wall is tens of kilobytes. The comment and the code contradicted each other and the
dangerous direction was the live one: a 900-character interstitial was indexed as primary law and
*"Checking your browser before accessing the site"* came back `VERIFIED`.

Found by a reviewer reading the **call site** rather than the function, which is exactly where the
two disagreed.

### 🔴🔴 `intake` believed a hand-written `.meta.json`

The three trust levels, the no-flag lookalike refusal and the "silence is not a pass" doctrine were
all front-door controls on a house with an open side door: `intake` walks a plain writable directory
and read `trust` straight out of the file beside the download. A paste-site URL with a hand-written
meta took an **OFFICIAL** row in the human-facing library index. The label is re-derived from the
recorded URL now, the worse of the two answers wins, and an entry with no URL can claim nothing.

### 🔴 An extraction failure was reported as a change in the law

A new edition that could not be read produced `revision_diff(old, "")`: every sentence "gone", 0 %
similar, a report announcing the provision had been deleted in its entirety, and every banked
quotation marked lost. Refused now, with the true diagnosis.

### 🔴 Every ellipsis quotation was a permanent false alarm

`_bank_impact` used a substring test, and a quotation containing an ellipsis can never be a
substring of anything — so on **every** revision, every banked quotation citing with an ellipsis was
reported as no longer appearing, under a red heading saying it would come back as the fabrication
signal. The better the bank, the louder the false alarm, in the one document whose entire job is to
be believed. Fragments are now matched in order, without overlap.

### 🔴 The one handler whose purpose is to record a death recorded it nowhere

`bank_queue`'s top-level exception handler called `log(None, …)`, which returns immediately and
persists nothing unless `--verbose` is passed — which the harness never does. It finds a config now,
and falls back to stderr.

Self-test 383 → **401**.

> Adjudication: of the reviewer's findings, these six were confirmed by execution and applied. Its
> canary answer was correct. Three further claims turned out to be my own probes testing the wrong
> level rather than product defects, and are recorded as such rather than "fixed".

## [0.7.1] — 2026-08-05

**A refusal must not depend on an optional dependency being installed.**

`fetch_url` imported the network library before classifying the host. On a machine without it —
which is every CI runner, and that is how this was found — asking to download from a typosquat
answered *"install requests"* instead of *"REFUSED: this host wears an official name it is not
entitled to"*. A safety decision that depends on whether an optional package happens to be present
is not a safety decision. Classify, refuse, and only then ask whether the download is possible at
all. Verified by simulating a bare runner: both refusals fire with no network library importable.

> **`v0.7.0` is withdrawn rather than moved.** The tag existed for a few minutes, CI on it was red,
> and no release object was ever created — so nothing was consumed from it. It could have been
> quietly re-pointed at the fix; it was not, for the same reason `v0.5.0` was withdrawn instead of
> re-tagged the week before. **A tag must never denote two different trees.** The cost is one
> version number, which is cheap; a tag that silently changed meaning is not.

## [0.7.0] — 2026-08-05 · withdrawn, superseded by 0.7.1

Two things happened this round and they belong in one release: the toolkit learned to fetch the law,
and the main guard turned out never to have worked.

> **This is also the 0.6.1 that was planned.** The fixes and the new command were measured in the
> same sitting and share the same fixtures; splitting them into two tags would have published a
> version nobody ran end to end. If you are on 0.6.0, the hook fix below is the reason to upgrade,
> not the new command.

### 🔴🔴🔴 `quote_guard` was dead for any payload containing a non-ASCII character

The hook that catches an unverified quotation as it is written returned **exit 0 and said nothing**
whenever the event carried a single non-ASCII byte. Measured one variable at a time, calling it the
way the harness does — a subprocess with JSON bytes on stdin:

| stdin | console code page | result |
|---|---|---|
| UTF-8 bytes (what the harness sends) | cp1251 | **exit 0, silent** |
| the same bytes, `PYTHONIOENCODING=utf-8` | — | exit 2, fires |
| ASCII path, ASCII matter, **curly quotes in the quotation** | cp1251 | **exit 0, silent** |

The trigger is not an exotic file path. It is `U+201C` — the character a model emits and every
scraped source contains. `sys.stdin` decoded UTF-8 in the console code page, which is a single-byte
codec: it never raises, the JSON still parses, and every non-ASCII character silently becomes
something else. The quotation extractor then found nothing.

`_bootstrap` had forced UTF-8 on **stderr and stdout** since the first day of the project, with a
docstring explaining why. It never touched stdin. That asymmetry is the lesson worth carrying:
**the visible half of a symmetric defect gets fixed on day one, and the invisible half survives
indefinitely.** Mojibake going out is something you see; mojibake coming in is something that does
nothing.

Fixed by reading `sys.stdin.buffer` and decoding explicitly. And because a silent hook and a healthy
one produced the same observation — nothing — `quote_guard` now **writes one log line per
invocation naming the decision it reached**, including the quiet ones.

The "already raised this" memo moved out of the machine's temp directory into the matter, gained a
file scope and a 12-hour expiry. It was keyed on the hash of the quotation alone, so raising
something while drafting matter A silenced it for ever in matter B — and it silently poisoned the
experiment that was measuring the hook, because the first arm recorded the hash and every later arm
read as dead.

### 🔴🔴 The tool's own output was being indexed as primary law

`krokai sidecar` writes an extracted text layer next to each PDF, *inside a sources directory*.
`Corpus` walks `.md`. Nothing in the sidecar declared what it was, so it was indexed as law — and
the warning header of the sidecar itself came back as a **CLEAN verdict**: "Page breaks, signatures
and exact layout exist only there" verified, citing the sidecar as its source.

The mechanism that prevents this already existed (`run.SENTINEL`, honoured by `Corpus(sentinel=…)`)
and had never been applied to the one generator that writes into the library. The cure was sitting
next to the disease. The stamp is in the **content**, never a rule about the name or extension —
a sister project measured that an extension rule would have thrown out two genuinely downloaded
decisions.

`bank_queue` built its corpus without the sentinel at all, so the hook and `krokai check` were
grading against two different libraries.

### 🔴🔴 A signature field became searchable law

The AcroForm reader added in 0.6.0 fixed a real defect — a filled USCIS form reading as blank — and
opened a new one, which is the shape worth remembering: **fixing a false negative by widening what
gets indexed widens it too far unless something says stop.**

Every govinfo PDF is digitally signed; a `/Sig` field's value is a **dictionary** holding the PKCS#7
certificate chain, and `str()` of it went into the corpus. Measured on a signed fixture: 4 267
characters of certificate, from which the phrase *"U.S. Government Printing Office, Washington"*
came back **VERIFIED as law**.

Two independent tests now: the field type, and a refusal to stringify anything that is not a scalar.
`Off` in a text field is still kept; an unticked checkbox is still dropped.

### 🔴 A 40-page scan read as a document with a text layer

`no_text_layer` compared the whole document against a 200-character floor, so per-page furniture
accumulated and **the longer the scan, the safer it looked**. A 40-page PDF holding 7.8 characters a
page passed as readable. There is now a per-page rate as well as a total, applied from three pages
up so that a genuine one-page proclamation is not condemned.

### 🔴 The soft hyphen

`U+00AD` renders as a hyphen only where a line breaks and as nothing elsewhere — so it is never part
of the text, and it silently defeats every comparison and every search. A correct quotation of a
soft-hyphenated provision came back `PUNCTUATION` instead of `VERIFIED`, and a plain search for the
word missed entirely in the sidecar. Order is the whole fix: the character and the line break have
to go together, or the whitespace collapse welds a space into the middle of a word.

Zero-width space, ZWNJ and ZWJ go the same way. `strip_invisibles()` is shared with the sidecar
writer, which needs the repair without the whitespace folding — a sidecar with no line structure is
one nobody can read.

### 🔴 A failed download could verify as law

0.6.0 stopped excluding short text sources, because a real 71-character savings clause was being
thrown out and a correct quotation of it came back `NOT_FOUND`. A reviewer named the other side of
that trade the same week: a scraped `404 Not Found` body is also short, and indexing it made a
phrase from the placeholder **verify**.

Both are true, so the answer is neither. **Length was only ever a proxy** for "the download failed",
and the thing itself is readable — a failed download says what it is. The test is on the content now,
in two tiers: strings only a server says fire anywhere; ordinary English like *access denied* fires
only when it is essentially the whole file. That second tier exists because this project's own
negative control caught the first draft firing on *"the applicant was denied access to the record
and now argues that access denied in these circumstances violates due process"* — and excluding that
file would drop a real provision and make a correct quotation of it read as invented.

### 🔴 Secrets: a credential wrapped at a space

The whole-text pass folded lines with no separator, which recovers a break **inside** a token and
loses one **at a space**. Take the standard HTTP authorisation header: put the scheme keyword at
the end of one line and the credential at the start of the next, fold with no separator, and the
space the pattern requires is gone - so the detector missed it and the gate printed `clean` over a
live credential. Both joins are tried now.

> The illustration above deliberately describes the shape instead of spelling it. Writing the
> literal string here made this project's own publish gate refuse the release - correctly, because
> that string IS the shape of a credential assignment. The rule this project already had for
> personal data - *an incident is written with the word, never with the value* - turns out to
> cover credentials too.

The reviewer who named the class offered four worked examples and **every one of them was wrong** —
`-----BEGIN RSA \nPRIVATE KEY-----` still matches, because `[A-Z ]{0,24}` absorbs `RSA` with no
space needed. Right finding, wrong proof, separated by running it.

The cost is stated rather than hidden: the empty join can fuse two unrelated lines into something
key-shaped, and a false positive in a class with **no override** is a dead end for the user. So a
folded-only finding says it was folded and names both lines.

### Added — `krokai fetch` and `krokai intake`

The toolkit can now put the law on your disk itself, which is what its own `NOT_FOUND` advice has
been telling people to do since 0.1.0.

🔴 **No language model may stand between the server and the file.** An assistant asked to fetch a
regulation reaches for a web-fetch tool — and those tools *convert the page and answer a prompt
against it using a small fast model*. What comes back is generated text about the page, not a copy
of it. Save that into the library and every quotation is checked against a paraphrase while the
report says `VERIFIED`. The permitted path is `requests` → bytes → disk, unchanged; extraction
happens later, from the file, by the same readers everything else uses. `model_in_path: false` is
recorded in the metadata rather than promised in a docstring, and a file that claims otherwise is
refused with no flag to override it.

* **Three trust levels, and silence is not one of them.** The lookalike test is a *detector*, not an
  allow-list. A sister project printed a green tick whenever its typosquat detector stayed quiet and
  wrote a paste-site URL into its law library under a "PRIMARY SOURCE" header. A host this tool knows
  nothing about is `unknown`, says so in the file it writes, and needs `--allow-unknown-source`. A
  lookalike is refused outright and **there is no flag for it**.
* The destination of a **redirect** is classified as well as the URL you typed.
* An **HTTP 200 is not a document**: a body that says 404, a bot wall or a loading stub is refused.
* Downloads land in `.krokai/inbox/`, which is not a sources directory and is not searched. Nothing
  becomes a primary source by arriving; a person accepts it with `intake`.
* `intake` **refuses to file a document whose citation it cannot resolve.** Putting a file in a law
  folder is what makes it law here, so guessing where it goes is issuing that status at random.

🔴 **A revision is an event, not an update.** When the same address comes back with different bytes
the old edition is kept, the difference is written down **counted in sentences** (a unified diff
reports a chunk-boundary shift as a deletion, and a tool for spotting deletions must not overstate
them), and **every quotation in the bank is re-checked against the new text**. Verified live against
eCFR's dated snapshots of 8 CFR 245: 2024 against 2026 is 89.1 % unchanged, 57 sentences gone,
64 new — and the systematic replacement of *alien* with *noncitizen* throughout, including the
heading of § 245.23. Every banked quotation of that part would have turned red overnight, correctly
quoted and unverifiable, with nothing to distinguish it from an invention.

### Fixed — smaller, each measured

* A row added to the library index landed **below** the table when the file ended in prose, and
  markdown stops rendering a table at the first non-row line. It is inserted inside the table now, or
  refused loudly if there is no table; the write is atomic.
* The register is written through `os.replace`. `open(path, "w")` truncates before anything is
  written, so an interruption left an empty file where the record of every download used to be.
* The sidecar freshness key includes the extractor version. It was `mtime` alone — and a downloaded
  statute never changes, so every improvement to `read_pdf` would have left every sidecar on disk
  exactly as wrong as before, with the suite green and the changelog claiming the fix.
* The omission marker `* * *` survives non-breaking spaces and a line wrap between the asterisks.
* A query string no longer destroys a downloaded file's extension — the extension is the key that
  selects the reader, so `title-8.xml?part=245` saved as `title-8.xml-part-245` meant tags were never
  stripped and `&#xA7;` never unescaped. Caught by this module's own end-to-end run, which started
  producing quotations made of markup.

Self-test 344 → **383**.

## [0.6.0] — 2026-08-03

The release that came from being reviewed by the project this one was extracted from. It found
three defects by reading the source, and the sharpest one is the reason 0.5.0 is withdrawn.

### 🔴 0.5.0 IS WITHDRAWN — tag and release deleted, history rewritten

The 0.5.0 write-up of the grouped-identifier defect illustrated it **with the applicant's real
A-number and receipt number**, in four tracked files including two self-test fixtures. Those
values were published for roughly six hours in a single commit that was also the release tag.

They are gone from every reachable ref, but **treat them as disclosed**: GitHub can serve an
unreferenced object by its SHA until garbage collection, and anything that mirrored the repository
in that window kept a copy.

Two details worth carrying, because neither is obvious:

- **The self-test was what kept the values in the file.** They were the positive fixtures for
  `ALIEN_NUMBER`, so the detector fired on them and the suite went green. A passing test was
  evidence *for* the leak.
- **The probe line was printed on failure**, so the block leaked twice over: once by sitting in
  the file, once by publishing its fixture to the console whenever it went red.

The control that would have caught it now exists and is permanent — see *Added*.

### Fixed

- 🔴🔴 **The surname redaction did not exist.** `README` feature #6 promised the surname was cut;
  `FEATURES.md` explained it was configured per matter. In the code `gate()` had no `surnames`
  parameter, `config` had no such key, and no caller ever passed any. A brief carrying the
  client's full name passed the gate, which printed `clean`. Worse than a missed detection: the
  output asserted the opposite of what happened. Traced by an outside reviewer through the call
  chain; confirmed here by execution. `surnames` is now threaded from `casefile.json` through
  `gate`, `prepare` and `run_round`, the gate prints how many are configured — **including zero**
  — and the regression test runs the real CLI end to end, because every earlier probe called
  `scan()` directly and so supplied what the product did not.
- 🔴🔴 **`krokai quote` and `krokai check` disagreed on five of six realistic inputs.** One
  normaliser, three pipelines: the `check` path stripped markdown, the `quote` path did not. And
  the disagreement was not found-versus-missing — a quotation stopping one clause short of a
  limiter came back `TRUNCATED_CONDITION` one way and `PUNCTUATION` the other, so markdown residue
  **downgraded the most dangerous verdict this tool has into a cosmetic one**. `check()` now
  prepares the quotation itself and no caller can forget.
- 🔴 **`strip_markdown` deleted the CFR omitted-text marker `* * *` from quotations** while the
  corpus side deliberately kept it — the asymmetry `strip_scrape_artifacts` reasons about, seen
  from one side only. Markers are now preserved verbatim, and the negative control is that two
  adjacent bold spans are still stripped: the obvious pattern protects the `* *` between them.
- 🔴 **A source file under 200 characters was dropped from the corpus and the user was told to
  OCR it.** The floor answers "did the extraction fail?", which is a question about PDFs; applied
  to `.txt` and `.md` it threw out perfectly readable short provisions — a definition, a savings
  clause — and every quotation of them came back `NOT_FOUND`, which is this tool's fabrication
  signal. Short text sources are now indexed and reported separately, so a downloaded placeholder
  is still noticed without a real short provision being called invented.
- 🔴 **A filled PDF form read as a blank one.** Field values live in `/AcroForm /Fields` as `/V`,
  not in the page content, so a completed agency form and an empty one produced the same text.
  `read_pdf` now appends `field name = value` for every filled field, empty fields are not
  invented, and such a file is no longer diagnosed as a scan needing OCR.
- 🔴 **An exception message and a channel's stderr reached the report unscrubbed**, cut to 200
  characters — and this project's own gate docstring records that truncation is not a mask. Both
  now go through `scrub()`. This is what `scrub()` was written for; the port had dropped its call
  sites, which is why it looked like dead code.
- Secrets are scanned a second time over the whole payload with line breaks folded, because real
  briefs wrap and a key broken across a newline was invisible to every per-line pattern. Secrets
  only: for the class with an override, a manufactured adjacency would teach the `--allow-pii`
  reflex.
- The SSN probe used a value whose area code is real and issued, while the module claimed it was
  "in a range that was never issued". Replaced with one that violates three separate rules of
  SSA POMS RM 10201.035, cited in place.

### Added

- **`NO_SOURCE_ON_DISK` — a third bucket, because `NOT_FOUND` meant two things** and its own
  explanation said so: *"either the source is not downloaded, or invented."* Measured in the
  sister project on a real filing: **20 of 37 flagged items** were quotations of agency press
  releases whose sources are not in a corpus of law by construction. The genuine misses were
  hiding in them. A miss whose cited authority resolves to nothing on disk is now reported
  separately, counted separately, and never as a pass — and if the cited source **is** on disk,
  the verdict stays `NOT_FOUND` and says so, which is the stronger accusation.
- **A self-test that scans every file in the repository with the project's own detectors** and
  permits only the documented fictional values. The allow-list is a set of VALUES, never of
  filenames: exempting `redact.py` would have exempted the leak. It asserts its own coverage, and
  it proves it works by scanning a planted identifier in the same call. It caught the first draft
  of its own explanatory comment.
- `redact.FICTIONAL` — one home for every identifier-shaped literal in the tree, stating for each
  whether it is *documented invalid* by a primary source or merely *constructed implausible*.
- Every secret probe is assembled from fragments, so no key-shaped literal exists in the source.
  A reviewer measured their own scanner stripping five values out of this file before their model
  saw it; a `PUBLISH-AUDIT: PATTERN-SOURCE` declaration is prose, and no scanner reads prose.

## [0.5.0] — 2026-08-03 — WITHDRAWN, see 0.6.0

The release where the documented install command turned out to have never worked - found by
finally EXECUTING the install document in an empty folder instead of reading it - and where five
silent defects were confirmed by probe in one afternoon, every one of them a class already paid
for in the sister project this toolkit was extracted from.

### Fixed

- 🔴 **`python <clone>/krokai <command>` - the form INSTALL-FOR-AI.md prescribes - crashed with a
  relative-import error since the first release.** Directory-run gives `__main__.py` no parent
  package. Every earlier test had run `-m` from inside the clone, where the working directory
  quietly supplies what the documented command does not. `__main__.py` now bootstraps `sys.path`
  itself, and the self-test runs the package directory from a foreign working directory as a
  permanent regression lock.
- 🔴 **A citation could claim a neighbouring part's file.** `file_matches` compared numbers as
  substrings, so part 245 matched `8CFR-1245.2-EOIR.xml` and `part-245a`, and `usc 255` matched
  inside `1255` - and the address layer then BLESSED the wrong file. Numbers now match as tokens,
  in two name forms at once (separator-preserving and flattened), because each form is blind where
  the other sees: flattening finds `PM6020199…`, separators tell part 245 from part 245a.
- 🔴 **The name rule for numbered policy memoranda had never fired once**: the captured `602-0199`
  kept its dash while the flattened filename lost its own. Found by the verification suite for a
  different fix, which is the usual way.
- 🔴 **A truncated-but-alive PDF extraction beat a complete one.** The engine chooser only knew
  "fewer tokens = fewer split words", so 50 words could win over 5 000. Truncation is now measured
  in characters and splitting in tokens - splitting inserts spaces and cannot double the length;
  losing pages can - so the two failure modes cannot shadow each other.
- 🔴 **Two different quotations sharing their first 60 characters read as one banked entry.**
  Regulatory prose is full of shared openings ("The Secretary may in his discretion…"), and the
  second quotation silently never reached the queue. `in_bank` now compares the whole quotation,
  and a bank entry wrapped across several `> ` lines still matches.
- 🔴 **Alien numbers and receipt numbers written WITH separators walked through the outbound
  gate.** Real notices hyphenate them into groups; the rules and their probes both assumed the
  fused spelling, and a probe built from the same assumption as the rule verifies only itself.
  Grouped forms are now caught by rule, probe and negative control, and `Apt A-1` style unit
  numbers are caught too.

### Added

- **The lookalike detector now knows the NAMES of your official sources, not only the `gov`/`mil`
  labels.** `uscis.com` - the exact agency name in a foreign zone, not a typo - walked straight
  past the label test. Citation packs now declare `official_domains`, `krokai review` merges them
  into the grounding, and a host wearing a configured name as a whole label (`uscis.com`,
  `irs.com`, `uscis.phishing.example`) is flagged for a human. The residual stays printed instead
  of closed: a MISSPELLING (`ussciss.us`, live when checked) is undetectable by construction.
- **"One provision, two texts."** The same provision quoted both clean and flagged anywhere in the
  matter is now paired and reported - ported from a measured incident where a correction landed in
  a memorandum body and missed the exhibit caption below it, so the truncated copy sat exactly
  where the officer looks first. Fix every occurrence, not the first.
- **`krokai init` writes an assistant block into the matter's `CLAUDE.md`** (append/refresh
  between markers, never replacing the file), with the real commands for that machine rendered in.
  A project-root `CLAUDE.md` is the one instruction surface re-read at every session start and
  after every `/compact` - the block existed as a template since 0.1.0, and nothing in the install
  path had ever placed it. `doctor` now reports both post-compact mechanisms - hooks wiring and
  this block - each with the exact command when absent.
- **Every address-bearing citation shape now carries a `sample` sentence, and the self-test pushes
  each through `find_positions -> keys`** - the scanner's own pipeline. Ported from a sister-project
  incident where an address kind was verified by calling the parser directly while the recogniser
  feeding it never matched that citation style: a probe into a function cannot see a hole in the
  pipeline that feeds it.
- **A four-channel outside review of this very diff, adjudicated by execution.** Confirmed and
  fixed: the extraction chooser fired in the WRONG direction (a truncated alternate beat a
  complete primary because "more tokens" read as "split words") and its 1.01× hair trigger let
  two hyphen artefacts outvote a missing paragraph; the `245a` veto missed `part245a` written
  without a separator; `www.uscis.gov` in the configuration taught the lookalike detector
  nothing; grouped identifiers with non-breaking spaces, an `A#`-with-space form, an OCR'd
  lower-case one, `Suite B` and `PH-1204` walked through the gate; and the CLAUDE.md writer had
  three corruption
  vectors - orphaned markers, non-UTF-8 files, CRLF files - now refused or preserved, with the
  write made atomic. Refuted with traces and kept as controls: the planted canary (4 of 4
  channels refuted it, quoting the code), plus two findings whose premises the pipeline
  disproves. Self-test grew from 208 to 292 checks; every confirmed finding is locked open.

## [0.4.0] — 2026-08-02

The release where the tool that checks other people's sources was caught calling a Russian domain,
a Chinese domain and an Italian city **official United States law**.

Everything here began as a port: a separate, private matter running the same disciplines produced a
list of improvements, and the question was which of them generalise. Answering it meant reading this
code against that list — and the two worst findings were not on the list at all. Both were found by
running probes; neither by reading.

### Fixed

- 🔴🔴 **A substring test promoted hostile domains to `primary`** — the bucket that means *this is
  the law itself*. The line was `host.endswith(s) or s in host`, and the second half of it graded
  `www.milano.it` (`.mil` sits inside `milano`), `uscis.gov.ru`, `law.gov.cn`, `www.mil.kg` and
  `ecfr.i0.gov.cm` as official law. Suffix matching is now anchored to a label boundary, so `.gov`
  matches `uscis.gov` and never `uscis.gov.ru`. The host is parsed by `urllib.parse.urlsplit`
  rather than by hand, which closes the `@`-userinfo, fragment and query bypasses OWASP's testing
  guide lists — that part came from a reviewer, not from the author.
- 🔴 **A citation to a government-lookalike host graded `OK`.** Such a host landed in `other`, which
  carried no warning at all, so nothing downgraded the round. There is now a `lookalike` bucket and
  a `GOV_LOOKALIKE_CITED` code for a host wearing `gov`/`mil` as a whole label while ending
  somewhere else. It is deliberately **threshold-free**: four independent reviewers were asked
  whether a similarity score belonged here and all four said no, in four different ways — the
  sharpest being that an edit distance can name the edit while a ratio can only say `0.75`, and
  *that* difference is the difference between a tripwire and a superstition. The three shapes tested
  are live domains, checked by DNS on 2026-08-02, not invented examples.
- 🔴 **`DIRTY` with the reason withheld.** `NO_TELEMETRY` counted toward the verdict, so with an
  external harness installed — the commonest configuration — *every* answer was `DIRTY`, always;
  and the console printer skipped that one code when listing warnings. A flawless answer citing one
  genuine government URL printed `[DIRTY] codex 379.0s 1620B cited 1 URL(s) (official 1)` and
  nothing else. Instrument codes are now reported and printed, and do not grade: what the answer did
  and what the instrument could see are two axes.
- **`VERIFIED` claimed more than it measured.** It said *"present word for word in a primary
  source"*; what it establishes is *word for word in a file in your sources folder*. A repealed
  regulation, last year's edition and a truncated scrape all pass. Four reviewers, asked separately
  what this design could not see about itself, all four named the corpus: its provenance is
  asserted and never proven. That gap is **not closed here.** It is now stated in the verdict
  itself, in both READMEs, and at length under *What is deliberately not covered*.
- **`prove()` could not prove a statute, and would not say why.** It returned the same bare `False`
  for *the identity check failed* and for *you asked me to check nothing* — and a statute, a
  regulation or a treaty has no party name to check. Not-checked is now reported as not-checked.

### Added

- **The brief asks for the three things the grader was already grading on.** `DATED_EDITION_CITED`
  has downgraded rounds for as long as the analytics have existed, while nothing in the brief ever
  told a reviewer to distinguish the date a rule was published from the date it took effect. An
  instrument stricter than its instructions does not measure care; it measures guessing. Added:
  **effective date** (with the annual-edition trap named), **no unsupported synthesis** (joining two
  real sources into a proposition present in neither — both citations check out and the sentence
  between them exists nowhere), and **two layers in order** (collect the sources with no
  conclusions, then conclude only from what is physically in layer one). A self-test asserts that
  every grading code has something in the brief it grades against.
- **`krokai quote` prints the sentence before and the sentence after** a located quotation. Shown
  for a quotation that *passed*, which is the point: a flagged quotation already sends you to the
  source, and a verified one is the one nobody opens again. It does not replace the
  `truncated condition` verdict — that is a detector, deliberately narrow; this is two sentences
  handed to a person.
- **Unrecognised hosts are named in the round report.** A typosquat carrying no official-looking
  label cannot be caught by a label-based detector, and closing that with a threshold was rejected.
  So the hole is printed instead: `other` is no longer a silent bucket.

### Changed

- Eleven **negative controls** now exist as a separate exercise: each breaks one new check on a copy
  of the tree and requires the suite to go red. Two did not fire on the first attempt — the corpus
  window clamps could be deleted with the suite staying green, because the assertion had been
  written where the damage is *read* rather than where it is *produced*, and every caller cuts the
  window at a sentence boundary before anything downstream can see the overrun. Third measured
  instance in this project of a guard that is correct and uncovering.
- Self-test: 161 checks → 208.

## [0.3.1] — 2026-08-02

Everything the tag `v0.3.0` did not contain, because a changelog entry describing code its own tag
never held is the same defect 0.3.0 was about.

### Added

- **Continuous integration** — this project's argument for its hooks, turned on itself: *run the
  suite before you push* is a rule, and rules fire by topic. No secret, no vendor. It settles two
  claims no local run can: the **Python 3.9 floor** `INSTALL.md` states and nothing had ever
  verified (green on a real 3.9.25 runner), and the suite on a machine with **no PDF or .docx
  library** — the state a locked-down work laptop is actually in. Five jobs, Ubuntu 3.9/3.11/3.13
  and Windows 3.13.
- **A build badge**, which is the opposite of the numbers this release spent its time deleting: a
  claim with an error signal. If the suite breaks, the front page says so without anyone editing it.
- **An issue form for a wrong verdict**, asking for the four things that make one reproducible. The
  README asked for them in prose already; a form is a mechanism.

### Fixed

- 🔴 **`README.ru.md` was two sections behind `README.md`** — the second-opinion architecture, and
  worse, the **prior-art table**. That is not a translation gap: a Russian reader was shown a tool
  with no precedent and no invitation to name one. Both sections are written, and a test now requires
  the two versions to credit the same outside projects. The negative control names `eyecite` and
  `citereview` by URL when the table is removed.
- 🔴 **The CI step checking that `doctor`'s status agrees with its exit code died on its own first
  run**, and the tool was fine. GitHub runs `bash -e`, so `cmd; rc=$?` aborts the step the instant
  cmd is non-zero — before the line that would have reported it. **A check that captures an exit
  code cannot fail informatively under `-e`; it can only vanish.** `cmd || rc=$?` is the form that
  works.
- `actions/checkout` and `actions/setup-python` were pinned three majors back, and the runner was
  already printing a deprecation notice — a version written down once and never asked about again.

## [0.3.0] — 2026-08-02

The release made by re-reading what 0.2.0 said about itself before publishing it. Everything below
was found by checking the documents against the code, not by running the tool.

### Fixed — seven claims this project made about itself and got wrong

- **`krokai --version` printed `0.1.0`** while the changelog documented `0.2.0`. Two homes for one
  fact, and the executed one was the stale one. A self-test now reads the newest changelog heading
  and compares it with `__version__`.
- **The personal-data detector count read 11 in three shipped documents and 12 in the table**, ever
  since the house-number detector was added — in a file whose entire promise is that its numbers
  were measured rather than estimated.
- 🔴 **The guard written to catch exactly that could not see the sentence carrying it.** A
  deliberately falsified `99` sat in `README.md` through a clean run, because the check demanded the
  word *detectors* between the number and the class and the README's second count has none. Fixed
  twice over: the word is optional now, **and** every document must be shown to state *both* counts
  where the check can read them. Correctness alone would have gone on passing.
- **The tier-D stamp still carried the previous product name.** Renaming without noticing would have
  dropped every existing report back into tier C, which is incident 3 — the largest number in the
  whole log. The tool now writes one stamp and recognises several.
- **A supported install died with no verdict.** `channels.json` sits beside the package, so copying
  only `krokai/` — install method 4, the locked-down work laptop — killed the suite with a bare path
  list, in front of an installer told to stop and report if any check fails. `SystemExit` does not
  derive from `Exception`, so the obvious catch caught nothing.
- **The changelog described `LICENSE`'s copyright holder, and described it wrongly.** It points at
  the file now instead of restating it.
- Placeholder clone URLs (`github.com/<owner>/…`) in four documents, including both READMEs — the
  first command a new reader runs.

### Added

- **`selftest` reads the documentation now.** Stated detector counts are compared with the tables,
  every relative link in `README.md` must resolve to a file, and no shipped document may contain a
  placeholder. Six negative controls prove each check fails when it should. The suite's own count is
  deliberately written down nowhere: it changes on almost every commit, and a guard that fires on
  every commit is a guard someone deletes.
- **Rename safety as an assertion** rather than a memory: what gets stamped must carry the current
  name, and the previous name must still be recognised.

### Changed

- The tier-D sentinel written into new reports is `KROKAI-TOOL-OUTPUT`. Reports already stamped with
  the previous name are still recognised, and will stay recognised.

## [0.2.0] — 2026-08-02

Corrects an architecture error in 0.1.0 that was found by a reader, not by a test.

### Changed — the correction

0.1.0 shipped the checker and pushed the whole second opinion into a separate program, on the
grounds that two files covering one subject drift apart and the read-only copy rots first. That
reasoning is sound and it was applied to the wrong boundary.

What went across the line with the transport was not transport. It was **trust**: deciding whether
an answer is usable, deciding whether its *sourcing* is usable, recording what was sent and to whom,
and stopping your own instruction files from reaching a vendor. Those belong beside *check the
reviewer's quotations*, which nobody proposed to move out.

    a separate harness, if installed  ->  transport: get answers back
    this toolkit                      ->  trust: what may go out and what may be believed

The practical cost of the old boundary fell entirely on the reader: `review` without that other
program installed printed instructions and did nothing.

### Added

- **`consult.py` and `channels.json`.** Multi-model review with the channel set in configuration
  rather than code. Shipped channels are **command-line tools on subscriptions you already pay
  for — no API key**. The one metered kind ships disabled, and a self-test asserts that no metered
  channel is ever enabled by default.
- **A plan printed before anything is sent**: channel, vendor, transport, cost, and whether the
  binary is actually installed. `--dry-run` is a complete preflight and spends nothing.
- **Failure grading from machine codes, never prose.** The predecessor searched warning text for
  substrings, and marked FAILED the honest *"my search found no confirmation"* its own brief asks
  for; `not set` matched the finding *"the regulation does not set a deadline"*. Five negative
  controls now hold that line.
- **Grounding classification** of every URL a reviewer cites — primary, annual-edition snapshot,
  commentary — labelled **derived** wherever shown, because a model can print a URL it never opened.
- **A neutral working directory** before dispatch, because one agent CLI was measured injecting the
  instruction file of its launch directory into the vendor's context, outside the outbound gate.
- **`ANALYTICS.md` written every run, unasked** — an instrument report about the reviewers that
  states plainly it says nothing about whether they are right.
- Further self-checks. The total is deliberately not recorded here: it was written down as
  **123** while the suite actually stood at 147, which is the same defect this release is
  mostly about. `krokai selftest` prints the number it just ran.

### Changed by an outside review of this release

Four independent models were sent this design. Their disagreement was the product; two of them
converged on the same weakness, which is what made it credible.

- 🔴 **"Grounding" was renamed, because the word was doing work it had not earned.** Two reviewers
  independently attacked the same mechanism: a URL printed in an answer is produced by the *same
  process* that produces a fabricated quotation, so it is not an independent signal — and knowing
  that an official source ends in `.gov` is exactly the knowledge needed to mint a convincing one.
  Presenting the count as grounding manufactures corroboration out of the model's own assertion,
  which is this toolkit's founding failure repeated one level down. The counts stay, because *what
  an answer asks you to rely on* is worth knowing. The word that implied retrieval is gone, and the
  report now says **printing is not opening**.
- 🔴 **An annual edition is official law.** It was tabulated opposite `primary`, so a channel citing
  three government codifications printed as `primary 0` — which reads as *cited nothing official*
  and is false. It is the codification; it is simply not the text in force. Now counted as official
  **and** flagged as dated.
- **The exposure a second opinion creates is now printed in the plan**: *N independent vendors will
  each receive this material in full.* Multiplying the opinions multiplies the confidentiality risk,
  and naming it is not preventing it. In the plan rather than the documentation, because a warning
  in a README is read once.
- **Prior art added to the README** — `eyecite`, `citereview`, and three commercial tools, none of
  which the author had found.

Recorded and **not** adopted: two reviewers proposed storing an encrypted copy of every payload so a
ledger could reproduce it. That would create a second copy of the client's material inside the tool
built to stop exactly that. The whole ledger has since been cut — see below.

### Removed before release

- **Every record of what was sent where.** Three features, cut in sequence on the author's
  instruction: the persistent dispatch ledger, the brief hash printed before sending, and the
  per-vendor retention column in the plan. What replaced them is nothing, deliberately — the round
  produces the answers, the report, and the check of their quotations, and nothing outlives it.
  A self-test asserts all three stay absent, because each reads as obviously useful in isolation and
  would otherwise be reinvented by someone who could not see it had been weighed.

### Fixed — all seven found before the first paid round, six by reading the plan

- The same vendor would have been asked the same question **twice** when a harness was installed
  alongside a built-in channel — double cost, and two answers from one model read as two independent
  opinions agreeing.
- The completion marker was not passed to a delegated harness, so every complete answer would have
  been reported truncated, inviting a re-run and a second bill.
- `--harness-args` was accepted and silently ignored.
- The historical-edition check **could never fire**: URLs were lower-cased and the patterns were not.
  It ran, found nothing, and read as a clean result. Its own test caught it.
- A disabled-but-installed channel printed as `ready: yes`, which reads as *will run*.
- *"Installed but ignored by a flag"* printed as *"none installed"*, sending the reader to look for
  an installation problem that did not exist.
- 🔴 **"Quote the section IN FULL" was demanded of every brief**, including one containing no
  statutory text at all. Second measured instance of a false positive in this toolkit's own safety
  checks — and by its own doctrine that outranks a miss, because it teaches the reader to dismiss
  the whole class by reflex. Every requirement now declares when it applies.

## [0.1.0] — 2026-08-02

First release. Extracted from a working system that had been developed against a live matter over
several weeks, where every feature below was produced by a measured failure rather than a design
session. The complete list of those failures is the incident log in
[FEATURES.md](FEATURES.md#the-incident-log).

### Added

- **The checker.** Fifteen verdicts over every quotation in your drafts against every primary source
  on your disk. Three of them exist because a pass/fail tool answered *verified* about a defect that
  was heading for a filing: a quotation that stops one clause before the words limiting it, an
  ellipsis hiding the words that narrow a rule, and the right words under the wrong address.
- **Address binding.** *"Found in the corpus"* and *"found where you said"* are separate questions
  with separate failure modes. Four outcomes, and *"could not check"* is one of them — because for a
  document that gets filed, an unverifiable address must not render as a pass.
- **Citation packs** as data. Three ship — US federal, US immigration, US tax. Adding a body of law
  is a JSON file, not a code change.
- **The quote bank and the queue.** The bank is a decision a person makes and nothing writes to it
  automatically; the queue is a list of undone work that a hook writes after every turn. They are
  separate because automatic entry would bury the four quotations that matter under sixty-one that
  do not.
- **Three hooks** — the part that makes the rest happen without anyone remembering. The argument for
  them is a measurement: an instruction to check every quotation was obeyed while the task was about
  checking and **not once** across three rounds where the task was strategy. *Rules fire by topic,
  not by rule.*
- **A hook installer** that merges rather than replaces, backs up first, prints its diff, is
  idempotent and uninstalls exactly its own entries. Because a toolkit whose central mechanism needs
  a manual JSON edit will be installed with the mechanism missing.
- **PDF text sidecars.** Your file-search tool does not read PDFs and does not say so. In one
  measured library that was 67 files, 35 % of it, where every *"I searched and found nothing"* had
  been a false negative.
- **The outbound gate** — 10 credential detectors with no override, 11 personal-identifier detectors
  with one. It reports kind and line number and never the value. Its probe lines are derived from
  the pattern tables, so a newly added detector fails the suite until it is given one.
- **Prompt language** that gets an outside model to do legal research instead of refusing, with the
  measurement showing the refusal was about framing rather than subject matter — and the one line
  that measurably stops fabricated quotations.
- **Reviewer-answer auditing.** `krokai review --audit` runs every quotation from every outside
  reviewer through the same checker as your own drafts. This is the step an orchestration harness
  cannot do. ~~And it is the reason the two are separate programs.~~ **SUPERSEDED in 0.2.0** — that
  conclusion was wrong, and the correction is the headline of the next release.
- **A mutation bank.** Every defect class ever paid for, applied to quotations the checker already
  blessed, counting how many it still calls clean. Holes found for free rather than in a filing.
- **`casefile.json`.** The system this came from had absolute paths compiled into eleven scripts,
  including a cloud-synced folder name and a person's user account.
- **81 behavioural self-checks.** No network, no configuration, no credentials.

### Found by the toolkit's own tests, before release

Recorded because a changelog that lists only features is a sales document.

- An inserted negation was reported as `ALTERED` rather than `OPERATOR`. `ALTERED` is true and
  nearly useless — *"something after the halfway mark differs"* — when the thing that differs is
  `not`. The word-level comparison now runs at the anchor and upgrades the verdict.
- A hyphenation difference was reported as the drafter's punctuation problem rather than the corpus's
  damage, because the looser test ran first. Same evidence, opposite instruction. Narrower diagnosis
  first.
- `SCATTERED` was classified as both dangerous and clean. Caught by an invariant the suite asserts:
  every verdict must be in exactly one list, or anything that iterates will silently treat it as
  harmless.
- The mutation sample exercised one mutation of seven, because the sample quotation happened to
  contain no modal verb, no negation and no digit. A regression bank that only ever runs one
  mutation is not a regression bank.

### Found on the first run against real sources

- 🔴 **This toolkit's own quote-bank template was extracted as a quotation of law and reported
  `NOT_FOUND`** — a false alarm manufactured by its own template, which put house rules inside a
  blockquote. Blockquotes containing a markdown heading are now recognised as callouts; the test is
  narrow, because numbered lists inside quoted statutes are common and headings are not.
- *"Punctuation differs"* named no character, so the reader still had to diff it by hand — which
  means they do not, and the finding is skipped. It now names what differs: on the run that found
  this, ``the source also has `*` `` — a list bullet the drafter had silently swallowed while
  quoting across two items.

### Known limitations, stated rather than implied

- **It does not know whether a rule is still in force.** It compares against your disk. A repealed
  regulation verifies perfectly.
- **It cannot catch the right words under a pincite to the wrong page of the right document.** A
  published checklist once quoted a decision's editorial headnote while citing the page of the
  opinion, where the sentence differs by one word that mattered. Both sentences are genuinely in the
  PDF. No string comparison can catch this. It needs a reader.
- **A flag can mean the tool is wrong.** Your downloaded copy may itself be incomplete — measured, a
  scraped agency chapter held four of its six bullet points, so a correct quotation of the missing
  text came back flagged. The order in which to rule things out is printed with every miss.
- **Read `LICENSE` for the copyright holder; it is not restated here.** An earlier draft of this line
  named a holder the file did not contain — a second copy of a fact, disagreeing with the first. A
  fork should set the holder deliberately, and should know that a generator rewriting author names
  across a repository can silently mangle a copyright line. That has happened, in a sibling project,
  and it shipped that way for the repository's entire life because a per-file allowlist told the leak
  scan to skip `LICENSE`.

[0.3.1]: https://github.com/igorsaevets/krokai-law/releases/tag/v0.3.1
[0.3.0]: https://github.com/igorsaevets/krokai-law/releases/tag/v0.3.0
[0.2.0]: https://github.com/igorsaevets/krokai-law/commit/8c6648c
[0.1.0]: https://github.com/igorsaevets/krokai-law/commit/002f6d1

0.1.0 and 0.2.0 link to commits, not to releases: they were real states of this repository
and they were never published, so a release tag for either would be a link to something that
does not exist. 0.3.0 is the first published version.
