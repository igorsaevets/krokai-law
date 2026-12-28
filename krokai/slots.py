# -*- coding: utf-8 -*-
"""A criterion's EVIDENCE SLOTS - what the criterion needs, as data, and what the matter holds (K376, K377).

K377 (2026-12-17, decided by K377 part 1c from eleven architecture opinions, read whole and checked against the
code): a criterion's slots in the category data
(`petitions/<category>.json`) are exactly ONE `anchor` slot - the thing the criterion counts (an award, an article, a
judging engagement, a contribution) - and zero or more `companion` slots. A companion binds one of two ways, declared in
the data: by NAME (`"per": "<an attribute id of the anchor>"`: a dossier about a named body - an outlet, a grantor -
serving every anchor that names it; names join folded, a name no anchor carries is listed, a near one named «a misspelt
name?», never merged) or by FACT (`"per": "anchor"`: `facts add ... --for F-007` - a companion of those anchors only: a
request to judge, a letter about a contribution). Attributes are data (`attrs: [{id, type, vocab?, need?, noun?}]`);
the TYPES, the VOCABULARIES and the CHECKS are closed registries in this module that the data names by id - no list of
values, words or regexes lives in the data, and a new one is code + its incident + a pin. The slice test is tri-state:
said / not in the slice / not testable - untestable never prints «not in the slice».

The data carries law ADDRESSES and krokai's own questions, never the law's words (P5), and never a characterization:
`STOP_WORDS` refuses «major», «significant», «sufficient», «leading» ... in every slot string, and a slot's `decides`
names the attorney's questions only - the tool's line is generated from the types. A held slot is PRESENCE, never
adequacy: a later gate over slots (phase 8) is a completeness gate, never a merit gate.

K376's grammar still reads: `side: item|context` is the anchor / companion of a category file written before K377, and
the bank's old `- Side: item|context` entries are placed through a slot's `legacy` field. `--side item|context` writes
K376's lines unchanged; `--slot <criterion>/<slot> --set <attr>=<value>` writes `- Slot:` + `- Criterion:` (derived) +
`- For:` + one line per value. The salary sides (`--side own|benchmark`) are `salary.py`'s; a criterion that `compares`
takes one anchor - the own side's record, banked with `--side own` in the same `facts add` - and companions bound by
fact (K439u2-b), never a benchmark.

This module is in the judgement layer and never imports `petitions` (K194): the command loads the category and passes it
down. K376's own words, kept: the outlet checks (K372 §4.5) - a figure's period covers its item's date; the figure's
measure is named (visits are not unique visitors, copies printed are not readers); who stated it is named (the outlet
about itself, the petitioner or the employer is not an independent measure). Measured behind them: AAO
JUL142021_02B2203 (EB-1A, criterion (iii)) gave an editor's own figure of unique users a year no significant weight - no
objective source; the analytics figure beside it counted «total visits» for one month of 2016, years after the articles
of 2010 and 2012. Whether an outlet qualifies, whether a criterion is satisfied, whether evidence is enough: the
attorney's decision - krokai lists what holds each slot and what is empty (9 of 13 K372 panel answers raised UPL)."""
from __future__ import annotations

import calendar
import collections
import datetime
import re

from . import translations as T                 # K378g (D13): the leaf's one wording for a fact from a translation
from .normalize import normalise, strip_markdown

SIDES = ("item", "context")
MEASURES = ("visits", "unique-visitors", "page-views", "circulation", "copies", "readers", "viewers", "subscribers",
            "followers", "intended-audience")
# K439c2 (K439b D3): «grantor» - an award's own grantor writing about its award, never coverage by others (the
# `independent` check names it); appended last, so the older vocabulary's order and every banked value stand
# K439k (K439j D2): who issued a document about a contribution - a co-author, a client, a licensee, a funder (6 USCIS-PM
# F.2(B)(3): letters from those «well beyond the circle»; AAO MAR262026_02B2203 p.7, NOV172026_04B2203 p.7: letters from
# the schools where she trained or worked), appended after «grantor» so every banked value stands
# K439o (K439n2 D15): «organizer» - the venue's or organizer's own record of the display it mounted (a catalogue, a
# program, a venue page, a confirmation) is neither a grantor's nor an outlet's statement (ledger E-1648: a borrowed
# relation keeps its first criterion's noun); appended last, so the older vocabulary's order and every banked value
# stand. The `_says` line for an organizer reads «the organizer's own record of its {anchor}», as in «grantor»
RELATIONS = ("independent", "outlet", "petitioner", "employer", "grantor", "co-author", "client", "licensee", "funder",
             "organizer")
SOURCE_KINDS = ("audit", "analytics", "panel", "ranking", "government", "publisher", "survey")
RELATION_SAYS = {"outlet": "the outlet's own statement about itself", "petitioner": "the petitioner's own statement",
                 "employer": "the employer's statement", "independent": "an independent source",
                 "grantor": "the grantor's statement about its own {anchor}",   # K439e2: the anchor's id, `_says`
                 "co-author": "a co-author's statement", "client": "a client's statement",
                 "licensee": "the licensee's statement", "funder": "the funder's statement",
                 "organizer": "the organizer's own record of its {anchor}"}         # K439o: the display's organizer
# K439c2 (K439b D4): how an award names its recipient and what was received - printed postures a person picks from the
# document, never a finding (the Policy Manual's team-award sentence turns on whether the person is a recipient)
AWARD_RECIPIENTS = ("person", "person-and-others", "team-lists-person", "team-only", "employer-or-product")
AWARD_RESULTS = ("won", "placed", "finalist", "nominated", "honorable-mention", "fellowship", "grant", "participation",
                 "title", "other")
# K439e (K439d D4): who holds a membership and what its document records - printed postures a person picks from the
# document, never a finding (6 USCIS-PM F.2 and 2 USCIS-PM M.4: «Associations may have multiple levels of membership»;
# four voices and the AAO decisions K439d re-opened found a nomination, a licence or an employer's membership offered
# as the person's own)
MEMBERSHIP_HOLDERS = ("person", "employer-or-institution", "other")
MEMBERSHIP_RECORDS = ("admitted", "elected-or-elevated", "renewed-or-confirmed", "nominated", "invited", "applied",
                      "certified-or-licensed", "other")
# K439g (K439f D1-D3): what a published item is and prints, what its passage on the person discusses, what a figure of
# its outlet counts - postures a person picks from the copy, never a finding. Re-opened by K439f: the Policy Manual's
# marketing / paid-for sentence and its four considerations (6 USCIS-PM F.2, 9 of 9 found), 2 USCIS-PM M.4's «brief
# citation or passing reference», AAO OCT062026_01B2203 (an item marked «Advertisement»; online -> the website, print ->
# the printed publication), FEB112026_04B2203 (a press release), MAR262026_02B2203 / MAR312026_01B2203 (no role named,
# the business, briefly quoted). Sample 08 (K439d2): items sliced headline to date read complete.
PUBLISHED_MEDIA = ("print", "online", "broadcast", "book", "social-post", "other")
PUBLISHED_LABELS = ("nothing-printed", "sponsored-or-paid", "press-release", "contributor-or-user", "by-the-person",
                    "interview", "wire-copy", "other")
PUBLISHED_SUBJECTS = ("person", "person-and-others", "broader-topic", "team-names-person", "team-only", "brief-mention",
                      "employer-or-product", "other")
FIGURE_SCOPES = ("this-edition", "whole-site", "all-editions", "parent-brand", "other")
# K439g (K439f D4): the media a measure counts - a measure missing here (readers, subscribers, intended-audience) fits
# any medium, and an item of medium «other» or none is set beside nothing. K439f's examples (circulation for an online
# item, visits for a print one, followers for anything but a post) read as «the medium the measure belongs to»
MEDIA_OF = {"circulation": ("print", "book"), "copies": ("print", "book"),
            "visits": ("online", "social-post"), "unique-visitors": ("online", "social-post"),
            "page-views": ("online", "social-post"), "viewers": ("broadcast", "online", "social-post"),
            "followers": ("social-post",)}
NO_FIGURE = ("intended-audience",)            # a statement about whom the outlet is for: no count, no period to cover
# K439i (K439h D6): what an act of judging was, what its record records and whose work was judged - postures a person
# picks from the record, never a finding. Measured on sample 08 at f2988e0: an invitation, a committee page, a
# registry's count and a food-festival tasting all banked as «The judging done», each with a role word typed by hand
# and «not in its slice»; four voices and the AAO pages K439h re-opened (its record, section 2) name these grounds
JUDGING_KINDS = ("journal-review", "conference-review", "program-committee", "dissertation-committee", "funding-panel",
                 "competition-jury", "handling-editor", "admission-or-hiring", "other")
JUDGING_RECORDS = ("completed", "invited", "agreed", "listed", "appointed", "total", "own-statement", "other")
JUDGING_WHOSE = ("peers", "applicants", "entrants", "doctoral-candidates", "students", "staff", "other")
# K439k (K439j D1, D4): what a contribution is and how the person's name and part stand on its record; what a document
# about it is - postures a person picks from the record, never a finding. Measured on sample 08 at a10c491: a paper, a
# patent with its assignee and a software release all read as «title · date», and a license, a university's press
# release, a grant for work to come and a department's own memorandum all as «license-or-adoption», «media-coverage»
# or «funding», none with its issuer. The six first values stand in their old order (every banked value reads)
CONTRIBUTION_KINDS = ("paper", "preprint", "patent", "patent-pending", "software", "dataset", "method", "product",
                      "design", "business-model", "artistic-work", "athletic-work", "other")
CONTRIBUTION_PARTS = ("sole-author", "lead-author", "co-author", "sole-inventor", "co-inventor", "developer",
                      "team-member", "unnamed", "other")
SIGNIFICANCE_KINDS = ("letter", "citations", "license-or-adoption", "media-coverage", "funding", "other", "license",
                      "adoption", "commercial-use", "internal-use", "press-release", "future-work",
                      "standard-or-textbook", "repository", "agency-letter", "journal-standing")
# K439k3 (K439k2 D3): what a count about a contribution counts, and whether it leaves out self-citations - postures a
# person picks from the record. Measured on sample 08 at 1eba390: a profile export's «All citations: 212 h-index: 9»
# banked for one paper read one line, the same line a one-work report that leaves out self-citations would read.
# «not-citations»: a download or user count, for which a self-citation line would name a question no one asks
COUNT_SCOPES = ("work", "all-works", "venue", "other")
SELF_CITATIONS = ("excluded", "shown", "not-stated", "not-citations")
# K439m (K439l2 D1-D3, D5): what a piece of authorship IS and where it stands, and what the venue that printed it is -
# postures a person picks from the copy. Measured on sample 08 at 444711e: a preprint printing «It has not been peer
# reviewed», a retracted article carrying its banner, a trade-magazine column, an invited chapter and an article
# published after the received day read with no line; the audience question asked a preprint server and a handbook for
# readers or circulation. «in-press», not «accepted»: a vocabulary's values print in the empty anchor's hint (E-1643)
ARTICLE_KINDS = ("research", "review", "proceedings", "chapter", "book", "column", "commentary", "blog-post",
                 "preprint", "abstract", "talk", "thesis", "report", "other")
ARTICLE_STATUSES = ("published", "in-press", "submitted", "presented", "corrected", "expression-of-concern",
                    "retracted", "withdrawn", "unstated")
VENUE_KINDS = ("journal", "proceedings", "book", "magazine", "newspaper", "website", "repository", "other",
               "unstated")
VENUE_REVIEWS = ("peer", "editors", "abstracts", "invitation", "none", "unstated")
PUBLISHER_TIES = ("employer", "self", "other", "none")
# K439o (K439n2 D2, D3, D5, D6): what a display IS and prints, what its record is, where it took place, who runs it and
# how it chose the work, what the person's part was - postures a person picks from the copy, never a finding. Measured
# on sample 08 of unit 7 (invented exhibits: a trade fair, a talk, a collection record, an invitation, a review, the
# client's own list) and the AAO decisions K439n re-opened: the guide reads non-artistic exhibitions or showcases only
# as part of a comparable-evidence claim (6 USCIS-PM F.2(B)(1); 8 C.F.R. § 204.5(h)(4)) - whether an occasion is one is
# the attorney's reading; performances and screenings were read under (vii) in both directions (AUG102026_01B2203,
# OCT142026_02B2203, JUN052026_01B2203 on one side, APR072025_02B2203 on the other); a private collection was read as
# no public showing (Jan032008_01B2203)
DISPLAY_KINDS = ("exhibition", "art-fair", "festival-or-biennale", "screening", "performance", "online-showcase",
                 "collection-display", "trade-fair", "conference-or-talk", "retail-or-hospitality", "other", "unstated")
# K439o (K439n2 D3): what a record about a display IS - its own words a person picks from the file
DISPLAY_RECORDS = ("catalogue", "checklist", "program", "venue-page", "press-release", "invitation", "acceptance",
                   "venue-letter", "review", "installation-view", "collection-record", "loan-or-sale", "space-contract",
                   "own-list", "other")
# K439o (K439n2 D5): what the venue IS - a museum, a gallery, a trade expo, a school, a company's own hall
DISPLAY_VENUES = ("museum", "gallery", "art-center", "art-fair", "festival-or-biennale", "theater-or-concert-hall",
                  "cinema", "online-platform", "trade-expo", "conference", "retail-or-hospitality",
                  "school-or-university", "company-own", "other", "unstated")
# K439o (K439n2 D5): how the organizer of the display stands to the person; the empty value «none» is unprinted
ORGANIZER_TIES = ("employer", "self", "other", "none")
# K439o (K439n2 D5): how the venue chose the work shown - a jury, a curator, an invitation, an open call, a space the
# exhibitor pays for (never one is «selected by jury» or «curated» in the engine's words)
VENUE_SELECTIONS = ("jury", "curator", "invitation", "open-call", "paid-space", "none", "unstated")
# K439o (K439n2 D6): what the person's part in the displayed work was - a maker, a performer, a team-member, a curator,
# a company exhibiting its product; the engine never reads whether the work is the person's own
DISPLAY_PARTS = ("sole-creator", "co-creator", "team-member", "designer", "maker", "performer", "curator",
                 "company-exhibitor", "unstated")
# K439r (K439q2 D4): what a record about a role IS, who issued it and what it shows of the role - the kinds a person
# picks from the file (three voices of the K439p panel; the AAO decisions K439q2 re-opened read a title with no
# duties, an offer never taken up, an organization's own words and a founder's own letter apart); «letter» is the
# value `_is_letter` reads (a fact is a letter when registered or of the kind «letter»)
ROLE_RECORDS = ("letter", "appointment", "minutes-or-consent", "org-chart", "grant-record", "corporate-filing",
                "payroll-or-tax", "offer", "own-statement", "web-page", "other")
ROLE_ISSUERS = ("the-organization", "unit-head", "colleague", "client-or-partner", "funder-or-agency", "the-person",
                "other")
ROLE_SHOWS = ("duties", "reporting", "authority", "outcome", "peers", "title-and-dates", "other")
# K439r (K439q2 D5): what a source says about the organization - the shipped reputation slot held only a language and
# sent agents to the organization's own pages, so an «About us» page took the organization off the review list
REPUTATION_KINDS = ("ranking", "media", "grant", "funding", "customers", "size-or-age", "recognition", "other")
# K439u2-b (K439t2 D1, D5): what a record of the person's own pay IS, who paid it (as a person states it) and what a
# record behind an amount is. The AAO decisions K439t2 re-opened turn on a W-2 read apart from the person's own
# sentence, an offer apart from a pay statement, a company the person owns apart from an employer, and a bonus plan,
# an hours record or a share valuation behind a figure; an own side carried none of it
PAY_RECORDS = ("offer", "contract", "pay-statement", "tax-form", "tax-return", "payroll", "letter", "resolution",
               "grant", "invoice", "own-statement", "other")
PAY_FROM = ("employer", "client", "own-company", "other")
# K440o2b (K440n D4 b): who owns the paying company and who set the pay, and the deposits behind an amount - the AAO
# read invoices paid to a petitioner's own company as its revenue, no annual salary (JAN202026_04B5203), and an own
# company's figures as not backed by «invoices, bank statements, and/or tax returns» (MAR272025_04B5203)
PAY_SUPPORT = ("plan", "payroll", "hours", "valuation", "justification", "acceptance", "ownership", "bank-statement",
               "other")
# K439x2b (K439w D2-D5, K439x2 E3-E8): a work's commercial figures under (x) - what the work is, what a figure counts,
# whose figure it is and who reported it (postures: only the measure has slice words), and what records the person's
# own part in the work. Measured on the K439w sample (ten facts banked with no slot): a production's gross filed under
# one actor's name, streams offered as sales and a game offered as a performing-arts work read with no line
SUCCESS_KINDS = ("film", "recording", "stage", "concert", "tour", "broadcast", "other")
SUCCESS_MEASURES = ("box-office", "tickets", "attendance", "units", "sales-revenue", "streams", "views", "certification",
                    "rank", "ratings", "own-receipts", "other")
FIGURE_WHOSE = ("the-person", "a-group", "the-production", "unknown")
FIGURE_SOURCES = ("the-person", "a-party", "a-tracker", "a-certifier", "a-chart", "a-publication", "a-government",
                  "other")
PART_RECORDS = ("credits", "billing", "contract", "program", "statement", "letter", "other")
# K440c2 (K440b D2): what a credential evaluation itself says it rests on - one credential, several joined into one
# degree, or education and experience together (AAO MAR302026_03B5203: a three-year degree cannot be supplemented by
# experience or other education to equate to a four-year one - the officer's reading; 6 USCIS-PM E.9: an evaluation is
# advisory). As the evaluation words it, never whether the joining holds
EVALUATION_JOINS = ("one-credential", "several-credentials", "education-and-experience")
JOINS_WORDS = {"several-credentials": "several credentials", "education-and-experience": "education and experience"}
# K440i (K440h D2): whether a job was full-time or part-time, as its letter prints it and the person sets it - a closed
# value held to the slice (`VOCAB_RX`); krokai reads no words of the free-text schedule and turns no hours into a
# fraction (no decision K440h opened counts one)
TIME_BASES = ("full-time", "part-time")
# K440u (K440t D1): what the giver of a recognition IS, as a person states it from the giver's own record - the four
# kinds 8 C.F.R. § 204.5(k)(3)(ii)(F) names (live eCFR read 2026-12-27; the 1991 rule's page 60908 prints the same
# «governmental entities») and «other». What the giver is TO THE PERSON is a second value, the shared «relations»
# (an employer or a publisher is literally a business organization: the two never share one list); whether its
# recognition is the criterion's is the attorney's reading
GIVER_KINDS = ("peers", "governmental-entity", "professional-organization", "business-organization", "other")
# K440u (K440t D3): what the record of a recognition is - «letter» is the value `letter_register.candidate_sources`
# reads (a fact whose «Doc kind» is letter is a candidate of the letters register), as significance-kinds' «letter»
RECOGNITION_RECORDS = ("award", "certificate", "appreciation", "letter", "article", "grant-or-fellowship", "invitation",
                       "other")
# K440x2 (K440w D2): how a statement of the proposed endeavor says it is to be furthered - 6 USCIS-PM F.5(D)(3) asks
# whether through the person's duties at a particular employer or some other way (krokai's copy, read by K440w); the
# AAO read an existing company against the person's own startup as material to the first prong (SEP292025_07B5203, read
# 2026-12-28). A person's statement, never looked for in the slice; two statements that differ are set side by side
ENDEAVOR_THROUGH = ("employer", "own-company", "self-employment", "other")
# K440x2 (K440w D2): what the record that states the endeavor is - «letter» makes it a candidate of the letters register
ENDEAVOR_RECORDS = ("statement", "business-plan", "letter", "contract-or-offer", "other")
# K440x2 (K440w D2, D7): WHEN a record was offered, as a person states it - the AAO's material-change and new-evidence
# reading turns on it, not on the record's own date (Matter of Izummi, 22 I&N Dec. 169, 175-76; 8 C.F.R. § 103.2(b)(1),
# (b)(12)); the AAO split on whether a later description changed the endeavor or clarified it (MAR252025_09B5203 vs
# JUL152025_01B5203, read 2026-12-28) - a reading line, never a verdict
FILING_STAGES = ("with-petition", "rfe-response", "appeal-or-motion", "not-filed")
# K440x2 (K440w D3): what a record offered on the endeavor's importance is (doc-kind letter: the letters register)
IMPACT_RECORDS = ("report", "statistics", "designation", "article", "government-statement", "letter", "business-plan",
                  "other")
# K440x2 (K440w D4): who the record says stands to gain - a person's reading of the record, never looked for in its words.
# The four company values are the ones the gains check reads (6 USCIS-PM F.5(D)(3) speaks of benefits to a company or
# its clients alone); measured on K440v's sample: one company's letter of intent for its own clients and the person's
# own business plan stood under the prong with no line
IMPACT_GAINS = ("employer", "own-company", "other-company", "clients", "field", "region", "public", "government",
                "not-stated")
COMPANY_GAINS = ("employer", "own-company", "other-company", "clients")
# K440x2 (K440w D3; the K440x record §4.1, option (a)): what the writer of an importance record IS, apart from what it is
# TO THE PERSON (the shared «relations») - as K440u kept a giver's kind apart (GIVER_KINDS). Both are values of the
# record's own fact: a writer companion keyed by a companion's attribute is outside K377's grammar (`bind_of` binds a
# text attribute of the ANCHOR)
WRITER_KINDS = ("governmental", "quasi-governmental", "academic", "trade-or-professional-body", "company", "media",
                "the-person-or-own-company", "other")
# K440z3 (K440z D2): the second prong of Matter of Dhanasar - one fact per record offered for the person's position
# (26 I&N Dec. 884, 890; 6 USCIS-PM F.5(D)(3)). «position-factors»: the factor a person reads the record under, in the
# guide's order (a record offered for two factors is banked once per factor), never looked for in the slice;
# «position-records»: what the record is (plan and statement read as the person's own document, OWN_DOCS);
# «commitments»: what an interest or support record commits to, as a person reads its words - never an order of
# strength (AAO AUG172026_01B5203: the evidence SCOPS listed for the prong «may be helpful» and is «not required»)
POSITION_FACTORS = ("education-skills-knowledge", "record-of-success", "plan", "progress", "interest-or-support",
                    "other")
POSITION_RECORDS = ("degree-or-license", "patent-or-application", "publication-or-citations", "article", "plan",
                    "report", "letter", "contract-or-order", "investment-or-term-sheet", "grant-or-award",
                    "admission-or-program", "statement", "other")
COMMITMENTS = ("contract-or-order", "stated-commitment", "non-binding", "interest-only", "not-stated")
# K440z7 (K440z6 D3, D4): the third prong of Matter of Dhanasar - one fact per record offered on the balance of the
# waiver (26 I&N Dec. 884, 890-91; 6 USCIS-PM F.5(D)(3)). «waiver-factors»: the factor a person reads the record under,
# never looked for in the slice - the guide's three Dhanasar factors, its skills and «more specific considerations» in
# its order (notes 83-88 of the copy read 2026-12-28, «Current as of December 18, 2026»), the STEM combination (D)(4)
# names, and a shortage of workers, which (D)(3) speaks of apart; a government's interest is the writer's kind, a labor
# certification a record kind. «waiver-records»: what the record is - names reused from position-records and
# impact-records where they mean the same (a new value in a shared vocabulary would move the first two prongs' hints)
WAIVER_FACTORS = ("impracticality", "benefit-if-workers-available", "urgency", "skills-beyond-minimum",
                  "economic-impact", "job-creation", "stem-combination", "worker-shortage", "other")
WAIVER_RECORDS = ("letter", "statement", "plan", "report", "statistics", "designation", "government-statement",
                  "contract-or-order", "ownership-record", "payroll-or-employment-record", "labor-certification",
                  "degree-or-license", "other")
# K440z7 (K440z6 D3): where the guide and the decision read each factor - addresses only (the law's words live in the
# bank); the endnotes as the live chapter numbers them (83-88, read 2026-12-28 by `fetch`, equal to K440z6's copy)
WAIVER_AT = {"impracticality": "Matter of Dhanasar, 26 I&N Dec. 884, 890; 6 USCIS-PM F.5(D)(3), note 83",
             "benefit-if-workers-available": "Matter of Dhanasar, 26 I&N Dec. 884, 891, 893; 6 USCIS-PM F.5(D)(3), "
                                             "note 84",
             "urgency": "Matter of Dhanasar, 26 I&N Dec. 884, 891; 6 USCIS-PM F.5(D)(3), note 85",
             "skills-beyond-minimum": "Matter of Dhanasar, 26 I&N Dec. 884, 890; 6 USCIS-PM F.5(D)(3), notes 86-87 "
                                      "(20 CFR 656.17(i))",
             "economic-impact": "6 USCIS-PM F.5(D)(3), note 88 (Matter of Dhanasar, 26 I&N Dec. 884, 889)",
             "job-creation": "6 USCIS-PM F.5(D)(3), (D)(6)",
             "stem-combination": "6 USCIS-PM F.5(D)(4)",
             "worker-shortage": "6 USCIS-PM F.5(D)(3) - its sentence on a shortage of workers in the occupation"}
# K439u2-b (K439u2 P3, P4): the comparison flags an own side takes beside --slot <a salary criterion>/<its anchor> -
# `salary.problems` validates them (it refuses --statistic and a survey's --source-kind on an own side)
OWN_FLAGS = ("occupation", "soc", "occ_code", "unit", "pay", "basis", "period", "place", "currency", "prospective")
# K439u2-b: the bank lines a salary side writes (`salary.ATTRS`, read back lowercased) - a slot of a salary criterion
# never declares one (this layer never imports salary.py; a selftest pin holds the two equal)
SIDE_KEYS = ("occupation", "soc", "occ code", "unit", "pay", "basis", "period", "prospective", "place", "currency",
             "statistic", "source kind", "bound")
ITEM_FLAGS =("criterion", "source", "title", "date", "author", "language")
CONTEXT_FLAGS = ("source", "measure", "period", "source_kind", "relation")
SALARY_FLAGS = ("occupation", "soc", "unit", "pay", "place", "currency", "statistic")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
LANG_RE = re.compile(r"^[A-Za-z]{2,3}$")
_ONE_RE = re.compile(r"^((?:19|20)\d{2})(?:-(\d{2})(?:-(\d{2}))?)?$")
# K446 (C13): the words for a value of the date shape that names no day or month of the calendar (`_one` reads None)
NO_DATE = "no such date in the calendar (months 01-12, a day its month holds)"
_YEARS_RE = re.compile(r"^((?:19|20)\d{2})\s*[-–—]\s*((?:19|20)\d{2})$")
_MONTHS = [calendar.month_name[i].lower() for i in range(1, 13)]
_MEASURE_RX = {
    "visits": r"\bvisits?\b", "unique-visitors": r"\bunique\s+(?:visitors?|users?|browsers?)\b",
    "page-views": r"\bpage\s*-?\s*views?\b|\bpageviews?\b|\bpage\s+impressions?\b", "circulation": r"\bcirculation\b",
    "copies": r"\bcop(?:y|ies)\b", "readers": r"\breaders(?:hip)?\b", "viewers": r"\bview(?:ers?|ership)\b",
    "subscribers": r"\bsubscri(?:bers?|ptions?)\b", "followers": r"\bfollowers?\b"}
# K439x2b (K439x2 E4): each measure's words on the folded slice, calibrated on the K439w sample's ten slices («other»
# has none: never slice-tested). A chart's «album-equivalent units» fold streams and song sales into one unit (Luminate
# «Equivalent weighting», a search excerpt read 2026-12-25) - so the equivalent words are a stream's too
_SUCCESS_RX = {
    "box-office": r"\bbox[\s-]?office\b|\bgross(?:ed|es|ing)?\b|\btakings\b|\bticket\s+(?:sales|revenue|receipts)\b",
    "tickets": r"\btickets?\b(?!\s+(?:sales|revenue|receipts))|\badmissions?\b",
    "attendance": r"\battendance\b|\battend(?:ed|ees)\b",
    "units": r"\bunits?\b|\bcop(?:y|ies)\b|\bdownloads?\b|\bshipments?\b|\bshipped\b",
    "sales-revenue": r"\brevenues?\b|\bturnover\b|\bnet\s+sales\b|\bearned\b",
    "streams": r"\bstream(?:s|ed|ing)?\b|\b(?:album|track|song)[\s-]equivalent\b|\bequivalent\s+(?:album|unit)s?\b",
    "views": r"\bviews?\b|\bviewed\b|\bwatch\s+time\b",
    "certification": r"\bcertif(?:ied|ication|ications|ies)\b|\b(?:multi-?)?platinum\b"
                     r"|\b(?:gold|diamond)\s+(?:record|album|single|disc|status|certification)\b",
    "rank": r"\branks?\b|\branked\b|\branking\b|\bpositions?\b|\bpeak(?:ed|s)?\b|\bcharts?\b|\bcharted\b|\bno\.\s?\d+\b"
            r"|\bnumber\s+(?:one|\d+)\b|\btop[\s-]\d+\b|\b(?:\w+-)?highest\b|\bbest[\s-]selling\b",
    "ratings": r"\bratings?\b|\bviewers?\b|\bviewership\b|\baudience\s+share\b",
    "own-receipts": r"\broyalt(?:y|ies)\b|\bguarantees?\b|\bfees?\b|\bnet\s+receipts\b|\bcredited\s+to\b|\bshare\s+of\b"}


# ============================================================================================ the flags of facts add
def problems(a):
    """What is wrong with `facts add`'s item / context flags (lines; empty = fine). Only for --side item|context."""
    g = lambda k: getattr(a, k, None)                                          # noqa: E731
    side = g("side")
    out = []
    mine = ITEM_FLAGS if side == "item" else CONTEXT_FLAGS
    for k in SALARY_FLAGS + ("prospective",):
        if g(k):
            out.append("--%s describes a side of a salary comparison (--side own|benchmark), not --side %s"
                       % (k.replace("_", "-"), side))
    for k in set(ITEM_FLAGS + CONTEXT_FLAGS) - set(mine):
        if g(k):
            out.append("--%s belongs to --side %s, not --side %s" % (k.replace("_", "-"),
                                                                   "item" if k in ITEM_FLAGS else "context", side))
    if not (g("source") or "").strip():
        out.append("--side %s needs --source: the outlet (or other source) both sides name - one dossier per source"
                   % side)
    elif len(g("source").strip()) > 80:
        out.append("--source: a short label of the outlet (80 characters at most)")
    if side == "item":
        crits = criteria_of(g("criterion"))
        if not crits:
            out.append("--side item needs --criterion: the criterion id(s) it is evidence for, e.g. published-material "
                       "(a comma list when it serves several)")
        for c in crits:
            if not ID_RE.match(c):
                out.append("--criterion «%s»: a criterion id as `krokai agents --petition <category>` lists it" % c)
        # K446 (C13, K439x6's audit): «2024-13-12» matched the shape and died in `_date_rx` (an IndexError, exit 1);
        # «2024-02-30» was taken - a date is read through `_one`, the reader every timing line uses
        if g("date") and (not _ONE_RE.match(g("date").strip()) or _one(g("date")) is None):
            out.append("--date «%s»: %sthe item's date as YYYY-MM-DD (or YYYY-MM, YYYY when the copy prints no more)"
                       % (g("date"), (NO_DATE + " - ") if _ONE_RE.match(g("date").strip()) else ""))
        if g("language") and not LANG_RE.match(g("language").strip()):
            out.append("--language «%s»: a language code, e.g. ru, es, zh" % g("language"))
    else:
        if g("measure") and g("measure") not in MEASURES:
            out.append("--measure «%s»: one of %s" % (g("measure"), ", ".join(MEASURES)))
        if g("period") and span(g("period")) is None:
            out.append("--period «%s»: the span the figure is for - 2016, 2016-09, 2016-09-14, 2015-2017 or "
                       "2016-01..2016-06" % g("period"))
        if g("relation") and g("relation") not in RELATIONS:
            out.append("--relation «%s»: one of %s" % (g("relation"), ", ".join(RELATIONS)))
        if g("source_kind") and g("source_kind") not in SOURCE_KINDS:
            out.append("--source-kind «%s»: for an outlet's figure one of %s" % (g("source_kind"),
                                                                                   ", ".join(SOURCE_KINDS)))
    return out


def criteria_of(s):
    return [c.strip().lower() for c in re.split(r"[,;\s]+", s or "") if c.strip()]


def entry_lines(a):
    """The bank lines `facts add` writes for --side item|context («- Side: item» ...)."""
    g = lambda k: " ".join(str(getattr(a, k, None) or "").split())             # noqa: E731
    out = ["- Side: %s" % a.side]
    if a.side == "item":
        pairs = (("Criterion", ", ".join(criteria_of(g("criterion")))), ("Source", g("source")), ("Title", g("title")),
                 ("Date", g("date")), ("Author", g("author")), ("Language", g("language").lower()))
    else:
        pairs = (("Source", g("source")), ("Measure", g("measure")), ("Period", g("period")),
                 ("Source kind", g("source_kind")), ("Relation", g("relation")))
    return out + ["- %s: %s" % (k, v) for k, v in pairs if v]


def add_lines(a, sl):
    """What `facts add` prints for a slot side: each declared value and whether its slice says it."""
    d = side_of({ln[2:].split(": ", 1)[0].lower(): ln.split(": ", 1)[1] for ln in entry_lines(a)})
    out = []
    if d["side"] == "item":
        out.append("side    : item of %s - in «%s»; `krokai petition status %s` sets it in its slot"
                   % (", ".join(d["criteria"]), d["source"], d["criteria"][0] if d["criteria"] else "<criterion>"))
        keys = ("title", "date", "author", "language")
    else:
        out.append("side    : context of «%s» - its dossier serves every item naming that source" % d["source"])
        keys = ("measure", "period", "source kind", "relation")
    for k in keys:
        v = d.get(k)
        if not v:
            if k in ("title", "date", "author", "measure", "period", "relation"):
                out.append("   %-12s -   🟡 not given - `petition status` names it" % k)
            continue
        s = said(k, v, sl)
        out.append("   %-12s %s%s" % (k, v, "   🟡 the slice does not say it - it rests on your word there"
                                      if s is False else ""))
    return out


# ============================================================================================ reading an entry
def side_of(e):
    """The slot attributes of one fact-bank entry (read_bank's dict), or None when it is no item / context side."""
    s = ((e or {}).get("side") or "").strip().lower()
    if s not in SIDES:
        return None
    d = {k: (e.get(k) or "").strip() for k in ("source", "title", "date", "author", "language", "measure", "period",
                                                "source kind", "relation")}
    d["side"] = s
    d["criteria"] = criteria_of(e.get("criterion"))
    d["key"] = _fold(d["source"])
    return d


def _fold(s):
    return re.sub(r"\s+", " ", normalise(strip_markdown(s or ""))).strip().casefold()


def _one(s):
    """(first day, last day) of «2010», «2010-03» or «2010-03-04»; None when it is none of them."""
    m = _ONE_RE.match((s or "").strip())
    if not m:
        return None
    y, mo, d = int(m.group(1)), m.group(2), m.group(3)
    try:
        if not mo:
            return datetime.date(y, 1, 1), datetime.date(y, 12, 31)
        mo = int(mo)
        if not d:
            return datetime.date(y, mo, 1), datetime.date(y, mo, calendar.monthrange(y, mo)[1])
        day = datetime.date(y, mo, int(d))
        return day, day
    except ValueError:
        return None


def span(s):
    """(first day, last day) of a period - one value, «2015-2017», or «A..B»; None when it reads as none."""
    s = (s or "").strip()
    one = _one(s)
    if one:
        return one
    m = _YEARS_RE.match(s)
    a, b = (m.group(1), m.group(2)) if m else (s.split("..", 1) if ".." in s else (None, None))
    a, b = _one(a), _one(b)
    if not a or not b or a[0] > b[1]:
        return None
    return a[0], b[1]


def _date_rx(s):
    """Regexes for the ways a copy prints the value «2010», «2010-03» or «2010-03-04» (folded text).
    K446 (C13): none for a value that is no date of the calendar - month 13 indexed past `_MONTHS` (an IndexError
    under `facts add`, `petition status` and `petition map`), month 00 read as December (`_MONTHS[-1]`: «2024-00-12»
    FOUND «December 12, 2024»)."""
    m = _ONE_RE.match((s or "").strip())
    if not m or _one(s) is None:
        return []
    y, mo, d = m.group(1), m.group(2), m.group(3)
    if not mo:
        return [r"(?<!\d)%s(?!\d)" % y]
    name = _MONTHS[int(mo) - 1]
    mon = r"(?:%s|%s\.?%s)" % (name, name[:3], "|sept\\.?" if name == "september" else "")
    if not d:
        return [r"\b%s,?\s+%s(?!\d)" % (mon, y), r"(?<!\d)%s[-/.]%s(?![\d-])" % (y, mo),
                r"(?<![\d/.])0?%s[/.]%s(?!\d)" % (mo.lstrip("0"), y)]
    dd, mm = d.lstrip("0") or "0", mo.lstrip("0") or "0"
    return [r"\b%s\s+0?%s(?:st|nd|rd|th)?,?\s+%s(?!\d)" % (mon, dd, y), r"(?<!\d)0?%s(?:st|nd|rd|th)?\s+(?:of\s+)?%s,?"
            r"\s+%s(?!\d)" % (dd, mon, y), r"(?<!\d)%s-%s-%s(?!\d)" % (y, mo, d),
            r"(?<![\d/])0?%s/0?%s/%s(?!\d)" % (mm, dd, y), r"(?<![\d.])0?%s\.0?%s\.%s(?!\d)" % (dd, mm, y)]


def said(attr, value, sl):
    """True / False - does the slice say this declared value; None when nothing can be held (a language, a kind)."""
    if not value:
        return None
    t = _fold(sl)
    if attr in ("title", "author"):
        return re.search(r"(?<!\w)%s(?!\w)" % re.escape(_fold(value)), t) is not None
    if attr == "date":
        return any(re.search(rx, t) for rx in _date_rx(value))
    if attr == "period":
        s = value.strip()
        m = _YEARS_RE.match(s)
        ends = [m.group(1), m.group(2)] if m else ([p.strip() for p in s.split("..", 1)] if ".." in s else [s])
        return all(any(re.search(rx, t) for rx in _date_rx(p)) for p in ends)
    if attr == "measure":
        rx = _MEASURE_RX.get(value)
        return None if rx is None else re.search(rx, t) is not None
    if attr == "relation":
        return None
    return None


# ============================================================================================ the registries (K377)
# K439z3b (K439z3 E1, K439z D5): «criterion» - one of the category's criterion ids, a person's statement of which
# criterion a piece of comparable evidence stands in for (the regulation ties comparable evidence to a criterion that
# does not readily apply to the occupation; the guides' examples tie each to one criterion). Never looked for in the
# slice; its values are the category's «criteria» ids, computed by `slots_of` on a COPY of the attribute - never the
# one-time route (F.2: no comparable evidence for the one-time achievement), never stored in the data. Measured by
# K439z3: a `text` attribute would read every banked id «not in its slice», and a vocabulary is one list for every
# category while EB-1A and O-1A hold different criteria in one slot shape (the k377b twins pin)
TYPES = ("text", "date", "period", "vocab", "lang", "criterion")
VOCABS = {"measures": MEASURES, "source-kinds": SOURCE_KINDS, "relations": RELATIONS,
          # K377: what a document about a contribution IS - a kind of document, never how much it weighs (K439k: widened)
          "significance-kinds": SIGNIFICANCE_KINDS,
          "contribution-kinds": CONTRIBUTION_KINDS, "contribution-parts": CONTRIBUTION_PARTS,
          # K439k3: a count about a contribution - its scope and its self-citations
          "count-scopes": COUNT_SCOPES, "self-citations": SELF_CITATIONS,
          "award-recipients": AWARD_RECIPIENTS, "award-results": AWARD_RESULTS,
          "membership-holders": MEMBERSHIP_HOLDERS, "membership-records": MEMBERSHIP_RECORDS,
          "published-media": PUBLISHED_MEDIA, "published-labels": PUBLISHED_LABELS,
          "published-subjects": PUBLISHED_SUBJECTS, "figure-scopes": FIGURE_SCOPES,
          "judging-kinds": JUDGING_KINDS, "judging-records": JUDGING_RECORDS, "judging-whose": JUDGING_WHOSE,
          # K439m: a piece of authorship and the venue that printed it
          "article-kinds": ARTICLE_KINDS, "article-statuses": ARTICLE_STATUSES, "venue-kinds": VENUE_KINDS,
          "venue-reviews": VENUE_REVIEWS, "publisher-ties": PUBLISHER_TIES,
          # K439o: a display and its venue - what each is, what records it, who runs it and how it chose the work
          "display-kinds": DISPLAY_KINDS, "display-records": DISPLAY_RECORDS, "display-venues": DISPLAY_VENUES,
          "organizer-ties": ORGANIZER_TIES, "venue-selections": VENUE_SELECTIONS, "display-parts": DISPLAY_PARTS,
          # K439r: a role's other records and what is said of its organization
          "role-records": ROLE_RECORDS, "role-issuers": ROLE_ISSUERS, "role-shows": ROLE_SHOWS,
          "reputation-kinds": REPUTATION_KINDS,
          # K439u2-b: the record of an own pay, who paid it, and a record behind an amount
          "pay-records": PAY_RECORDS, "pay-from": PAY_FROM, "pay-support": PAY_SUPPORT,
          # K439x2b: a work's figures, whose they are, who reported them, and the person's part in the work
          "success-kinds": SUCCESS_KINDS, "success-measures": SUCCESS_MEASURES, "figure-whose": FIGURE_WHOSE,
          "figure-sources": FIGURE_SOURCES, "part-records": PART_RECORDS,
          # K440c2: what a credential evaluation says it rests on
          "evaluation-joins": EVALUATION_JOINS,
          # K440i: a job's time basis (the ten-years anchor)
          "time-bases": TIME_BASES,
          # K440u: a recognition's giver and its record (EB-2 NIW, 8 C.F.R. § 204.5(k)(3)(ii)(F))
          "giver-kinds": GIVER_KINDS, "recognition-records": RECOGNITION_RECORDS,
          # K440x2: the first prong of Matter of Dhanasar - its statements of the endeavor and its importance records
          "endeavor-through": ENDEAVOR_THROUGH, "endeavor-records": ENDEAVOR_RECORDS, "filing-stages": FILING_STAGES,
          "impact-records": IMPACT_RECORDS, "impact-gains": IMPACT_GAINS, "writer-kinds": WRITER_KINDS,
          # K440z3: the second prong - the factor a record is offered for, what it is and what it commits to
          "position-factors": POSITION_FACTORS, "position-records": POSITION_RECORDS, "commitments": COMMITMENTS,
          # K440z7: the third prong - the factor a record is offered on and what it is
          "waiver-factors": WAIVER_FACTORS, "waiver-records": WAIVER_RECORDS}
# the per-value slice words the code has; a vocabulary without them: untestable
VOCAB_RX = {"measures": _MEASURE_RX, "success-measures": _SUCCESS_RX,
            "time-bases": {"full-time": r"\bfull[\s-]?time\b", "part-time": r"\bpart[\s-]?time\b"}}
# K439o (K439n2 D2): the guide's own reading of a non-artistic occasion, set beside a trade fair, a talk, a shop -
# what the occasion was stays the attorney's reading (6 USCIS-PM F.2(B)(1); 8 C.F.R. § 204.5(h)(4))
_NON_ARTISTIC = ("the guide reads non-artistic exhibitions or showcases only as part of a properly supported claim of "
                 "comparable evidence (6 USCIS-PM F.2(B)(1); 8 C.F.R. § 204.5(h)(4)) - what the occasion was is the "
                 "attorney's reading")
# K439c2 (K439b D5 a-b): a banked value that a person must read before filing - one 🟡 line each, never the exit code.
# Re-opened by K439b: the Policy Manual's team-award sentence and «as opposed to the employer's receipt» (6 USCIS-PM
# F.2), a nomination offered as the award (AAO DEC102025_03B2203), venture funding offered as one (AAO MAR312026_01B2203).
_NOT_THE_PERSON = "whether the person is one of its recipients is the attorney's reading"
VOCAB_READ = {
    "award-recipients": {
        "team-only": "a team or group award that does not list the person - %s (a team's list of members, if one "
                     "exists, is the copy to bank)" % _NOT_THE_PERSON,
        "employer-or-product": "given to an employer, a company or a product - %s" % _NOT_THE_PERSON},
    "award-results": {v: "not a win or a place - what the person received is the attorney's reading"
                      for v in AWARD_RESULTS if v not in ("won", "placed")},
    # K439e (K439d D5 a): a nomination, an invitation, an application, a certification or a licence offered as the
    # membership, and a membership held in an employer's or an institution's name
    "membership-records": {v: "not an admission - whether the person is a member at that level is the attorney's "
                              "reading" for v in ("nominated", "invited", "applied", "certified-or-licensed")},
    # K440r2 (K440q D7): «other» too - MAY282026_03B5203 p.4: «neither of these certificates were issued to the
    # Beneficiary»
    "membership-holders": {"employer-or-institution": "held in the name of an employer or an institution - whether the "
                                                      "person is a member at that level is the attorney's reading",
                           "other": "held in a name neither the person's nor an employer's or an institution's - "
                                    "whose membership it is, is the attorney's reading"},
    # K439g (K439f D1): what the item prints about how it was made - never «nothing-printed» (silence is no «not paid»)
    "published-media": {"social-post": "a post on a social media account - what it is under the criterion's words is "
                                       "the attorney's reading"},
    "published-labels": {
        "sponsored-or-paid": "the item prints that it was sponsored or paid for - whether paid content counts is the "
                             "attorney's reading",
        "press-release": "a press release - who wrote and sent it, and whether it counts, is the attorney's reading",
        "contributor-or-user": "written by a contributor or a user of the outlet, not its staff - the attorney's reading",
        "by-the-person": "written by the person - whether a piece by the person counts here is the attorney's reading",
        "wire-copy": "the same text from a wire service or another outlet - which copies are one item is the attorney's "
                     "reading",
        "other": "another label the item prints - the attorney reads it"},
    # K439g (K439f D2): a passage that does not discuss the person or the person's work
    "published-subjects": {
        "broader-topic": "a broader topic - how far the passage discusses the person is the attorney's reading",
        "team-only": "names a team, not the person - whether the person is discussed is the attorney's reading",
        "brief-mention": "a brief mention or citation of the person - the attorney's reading",
        "employer-or-product": "on the employer, a company or a product - whether the person is discussed is the "
                               "attorney's reading",
        "other": "another subject - the attorney reads the passage"},
    # K439g (K439f D3): a figure of more than the edition, site or program the item ran in
    "figure-scopes": {v: "the figure counts more than the edition, site or program the item ran in - which figure is "
                         "the item's is the attorney's reading" for v in FIGURE_SCOPES if v != "this-edition"},
    # K439g (K439f D4; AAO APR162026_03B2203: followers on Instagram offered as the audience)
    "measures": {"followers": "a count of the accounts that follow - not of those who read, watched or bought the item; "
                              "what the figure shows is the attorney's reading"},
    # K439i (K439h D7; the pages re-opened by K439h, its record section 2)
    "judging-records": dict(
        # 6 USCIS-PM F.2(B)(1): its journal example asks for the request AND proof that the review was completed; USCIS's
        # EB-1 page («asked to judge») reads to a client as if the invitation were the act
        {v: "not a record that the work was judged - whether the person judged it is the attorney's reading"
         for v in ("invited", "agreed", "appointed")},
        # AAO MAY232017_01B2203 p.4 (listed on an editorial board, no manuscript reviewed); SEP032026_03B2203 p.8 (a
        # speaker, presenter, announcer or host role with no ratings or judgment shown)
        listed="a listing or a role on a committee, board, panel or program - whether the person judged any work there "
               "is the attorney's reading",
        # K439h D4: a service's or a body's count of several acts is one anchor - never a companion of each act
        total="a count of several acts, not one - which acts it counts, whether any is banked on its own, and whether "
              "its day is the acts' or the count's is the attorney's reading",
        # K439h D5: who made the record - a CV, a profile or the person's statement is the person's own word
        **{"own-statement": "the person's own statement (a CV, a profile, a declaration) - whether the body's own record "
                            "of the judging is in the file is the attorney's reading",
           "other": "another record - the attorney reads it"}),
    "judging-whose": {
        # AAO MAY052026_03B2203 p.3 («Students are not professionals and are not yet "in the field"»), MAR132026_04B2203 p.3
        "students": "the work of students - whether students' work is the work of others in the field is the attorney's "
                    "reading",
        # AAO MAY172019_01B2203 p.3 (subordinates and co-workers), OCT052026_02B2203 p.5 («routine employment functions»)
        "staff": "the work of the person's own staff, subordinates or coworkers - whether that was judging or the job's "
                 "routine duties is the attorney's reading",
        "other": "other people's work - whose it was is the attorney's reading"},
    "judging-kinds": {
        # AAO MAR242026_01B2203 p.4 (an admissions committee, the role undescribed), MAR262026_01B2203 p.6 (an
        # association's admissions against the petition's field)
        "admission-or-hiring": "admitting or hiring people - whose work was judged there, and in what field, is the "
                               "attorney's reading",
        "other": "another kind of judging - the attorney reads it"},
    # K439k (K439j D4; the pages re-opened by K439j, its record section 2)
    "contribution-kinds": {
        # 6 USCIS-PM F.2(B)(1) and 2 USCIS-PM M.4(C)(2) on a pending patent: «generally requires» / «will likely require»
        # more evidence, such as detailed reference letters - the line names neither guide's verb
        "patent-pending": "a patent applied for and not yet granted - the Policy Manual looks beyond the application for "
                          "evidence that the work is original; what this record shows is the attorney's reading"},
    "contribution-parts": {
        # the two determinations (F.2 / M.4): the person made the contribution - a team's work names whose part?
        "team-member": "one of a team that made the work - the person's own part in it is the attorney's reading",
        "unnamed": "the record does not print the person's name - whose work it is is the attorney's reading",
        "other": "another part the record prints - the attorney reads it"},
    "significance-kinds": {
        # F.2(B)(1): work that attracted attention or commercialization - a license grants a right; what followed it?
        "license": "a right granted - whether the work was then used, sold or paid for under it is the attorney's "
                   "reading",
        # AAO NOV172026_04B2203 p.7: letters from the schools where she trained or worked do not show the wider
        # implementation beyond those institutions
        "internal-use": "use inside the person's own employer, school or clients - whether the work was taken up beyond "
                        "them is the attorney's reading",
        # as published material's press-release line (K439g): who wrote and sent it
        "press-release": "a press release - who wrote and sent it, and whether it counts, is the attorney's reading",
        # AAO MAR252026_01B2203 p.6: research proposed and yet to be undertaken cannot be weighed
        "future-work": "funding or a plan for work still to be done - what it shows of work already done is the "
                       "attorney's reading",
        # F.2 / M.4: funded, patented or published work «will not necessarily establish, on its own»
        "funding": "funding of the work - what others did with the work beyond funding it is the attorney's reading",
        # the K377 value, kept for every banked fact: the two it joins are kinds of their own since K439k
        "license-or-adoption": "a license or an adoption, not said which (license / adoption) - what it shows is the "
                               "attorney's reading",
        # F.2(B)(1) «highly cited relative to others' work in that field»; AAO MAR252026_05B2203 (a career's figures),
        # MAR252026_01B2203 p.6 and NOV192026_01B2203 p.7 (self-citations not shown).
        # K439k3: since the count slot, its scope, counter, self-citations and comparison are values of their own there
        "citations": "a citation figure - bank it in the count slot (--slot original-contributions/count --for <the "
                     "work>): its scope, who counted, its self-citations and what it is set beside stand beside it; "
                     "what it shows is the attorney's reading",
        # F.2(B)(2) weighs a venue at the final merits; M.4(C)(2) lists a journal's standing among O-1A's examples
        "journal-standing": "the standing of the journal or venue that printed the work - what it says of this work, and "
                            "at which step, is the attorney's reading"},
    # K439k3 (K439k2 D3; the guides re-read by K439k2, its record section 2)
    "count-scopes": {
        # AAO MAR252026_05B2203 (a career's citation figures offered for one contribution); F.2(B)(2) [252] reads «the
        # total rate of citations to the person's body of published work» among the final merits' examples
        "all-works": "a figure of all the person's works (a career total, an h-index), not of this work alone - which "
                     "part of it is this work's, and at which step it is read, is the attorney's reading",
        # F.2(B)(2) [250]: a journal's impact factor among the final merits' examples
        "venue": "a figure of the journal or venue that printed the work (an impact factor, a ranking), not of the work "
                 "- what it says of this work, and at which step, is the attorney's reading",
        "other": "another scope the record prints - the attorney reads it"},
    "self-citations": {
        # AAO MAR252026_01B2203 p.6 and NOV192026_01B2203 p.7: citation figures that did not show how many were the
        # person's or the co-authors' own
        "not-stated": "the record does not say whether the figure leaves out self-citations - how many are the "
                      "person's or the co-authors' own is the attorney's reading"},
    # K439m (K439l2 D2, D3, D5; the law re-opened by krokai's reader, the K439l2 record section 2). No line for a
    # research or review article, a chapter, a published piece, a journal, a peer-reviewed or edited venue, no tie
    "article-kinds": {
        # sample 08's A-3 «This is a preprint. It has not been peer reviewed.»; 6 USCIS-PM F.2 «Scholarly articles are
        # also generally peer reviewed by other experts in the field of specialization.»
        "preprint": "a preprint, posted before or without a journal's review - whether it is a scholarly article in a "
                    "professional publication is the attorney's reading",
        # F.2 fn 29 = M.4 fn 33 (conferences that peer review and publish presentations in proceedings); AAO
        # MAR252026_05B2203 (presentations as comparable evidence); DEC182024_03B2203 («whether or where these articles
        # and presentation were published»)
        "abstract": "an abstract or a poster - whether it appeared as an article in a publication is the attorney's "
                    "reading",
        "talk": "a talk or its slides - whether it was published as an article, or is offered as comparable evidence, "
                "is the attorney's reading",
        # AAO MAR312026_01B2203 p.9 (no footnotes or bibliographies, no peer review; not written for learned persons);
        # F.2 / M.4 «a scholarly article should be written for learned persons in that field»
        "column": "a column - whether it reports original research or discourse for learned persons in the field is "
                  "the attorney's reading",
        "commentary": "an editorial, a letter or a comment - whether it is a scholarly article is the attorney's "
                      "reading",
        "blog-post": "a blog post - whether it is a scholarly article in a professional publication is the attorney's "
                     "reading",
        # AAO OCT192020_01B2203 p.8 (a dissertation in a repository with no apparent selection process)
        "thesis": "a thesis or dissertation - where it was published, and whether that venue selects what it prints, "
                  "is the attorney's reading",
        # AAO NOV172026_01B2203 p.6 (the cover pages and the acknowledgement, no content of the guide itself)
        "report": "a report or a guide - whether its own content is in the record, and whether it is a scholarly "
                  "article, is the attorney's reading",
        # 8 C.F.R. § 204.5(h)(3)(vi) and § 214.2(o)(3)(iii)(B)(6) name articles; § 204.5(i)(3)(i)(F) (EB-1B) books
        "book": "a book - the regulation names articles; what a whole book is under it is the attorney's reading",
        # F.2 fn 29 = M.4 fn 33: proceedings that peer review and publish presentations «may qualify»
        "proceedings": "a paper in a conference's proceedings - the volume's own description says how it chose its "
                       "papers; whether the conference reviewed and published it is the attorney's reading"},
    "article-statuses": {
        # AAO Apr142011_02B2203 p.15 (articles that had already appeared prior to the date of filing),
        # APR182016_01B2203 (not a statement of intent to publish), MAR252026_06B2203 (out two months after filing)
        "in-press": "in press, not yet published (8 C.F.R. § 103.2(b)(1) looks to the facts at filing) - whether it "
                    "had appeared by the petition's filing is the attorney's reading",
        "submitted": "submitted, not yet published (8 C.F.R. § 103.2(b)(1) looks to the facts at filing) - whether it "
                     "had appeared by the petition's filing is the attorney's reading",
        # F.2 fn 29 = M.4 fn 33; AAO MAR252026_05B2203
        "presented": "presented at a meeting, not said to be published - whether it appeared in a publication is the "
                     "attorney's reading",
        # no AAO decision on a retraction was found (K439l, four voices); sample 08's A-7 carries its banner inside
        # its slice - the publisher's notice is the document to read
        "corrected": "corrected by its publisher - the notice, its date and its words are what to read before it is "
                     "argued; what it changes is the attorney's reading",
        "expression-of-concern": "under the publisher's expression of concern - the notice, its date and its words "
                                 "are what to read before it is argued; what it means here is the attorney's reading",
        "retracted": "retracted by its publisher - the notice, its date and its words are what to read before it is "
                     "argued; what it means here is the attorney's reading",
        "withdrawn": "withdrawn - the notice, its date and its words are what to read before it is argued; what it "
                     "means here is the attorney's reading",
        # AAO DEC182024_03B2203 («whether or where these articles and presentation were published»)
        "unstated": "where it stands is not stated - whether and where it was published is the attorney's reading"},
    "venue-kinds": {
        # F.2 criterion 6: «the circulation or readership relative to other media in the field (for major media)»;
        # AAO MAY152025_01B2203 p.5 (a publication not aimed at a particular field has a larger intended audience)
        **{v: "%s - its readers or circulation, set beside other media of the field, go in the publication's "
              "audience; what it is under the regulation's words is the attorney's reading" % w
           for v, w in (("magazine", "a magazine"), ("newspaper", "a newspaper"), ("website", "a website"))},
        # AAO OCT192020_01B2203 p.8 (a repository with no apparent selection process)
        "repository": "a repository or a preprint server - whether it selects what it posts is the attorney's "
                      "reading"},
    "venue-reviews": {
        # F.2 fn 29 = M.4 fn 33; sample 08's A-2 «selected the papers in these proceedings from extended abstracts»
        "abstracts": "papers chosen from their abstracts - whether the full papers were reviewed is the attorney's "
                     "reading",
        # sample 08's A-8 «The volume editors invited the authors of each chapter.»; F.2 «generally peer reviewed»
        "invitation": "the authors were invited - whether the pieces were reviewed by other experts in the field is "
                      "the attorney's reading",
        # AAO MAR312026_01B2203 p.9; F.2 / M.4 «written for learned persons in that field»
        "none": "the publication states no review - whether its pieces are written for learned persons in the field "
                "is the attorney's reading",
        "unstated": "how the publication decides what to print is not stated - whether its pieces are reviewed is the "
                    "attorney's reading"},
    "publisher-ties": {
        # K439l: four of four voices asked for the employer's or the person's own outlet; no law was re-opened for it -
        # the line names, never weighs
        "employer": "published by the person's employer - what the publication is under the regulation's words is "
                    "the attorney's reading",
        "self": "published by the person - what the publication is under the regulation's words is the attorney's "
                "reading",
        "other": "another tie to the person - the attorney reads it"},
    # K439o (K439n2 D2): the display's kind - the occasion the record describes, never its format or how it chose
    "display-kinds": {
        # performances and screenings were read under (vii) in both directions: AUG102026_01B2203, OCT142026_02B2203
        # and JUN052026_01B2203 read them under it, APR072025_02B2203 read the criterion as visual (K439n2 L15-L18);
        # MAR162026_02B2203 pp.9-10 (K439o's web pass) reads (vii) as implicitly for the visual arts and (x) as
        # expressly for the performing arts - its id stands beside APR072025's
        "screening": "a screening - the AAO has read this criterion for screenings in both directions "
                     "(AUG102026_01B2203, OCT142026_02B2203, JUN052026_01B2203; APR072025_02B2203, "
                     "MAR162026_02B2203) - the attorney reads it",
        "performance": "a performance - the AAO has read this criterion for performances in both directions "
                       "(AUG102026_01B2203, OCT142026_02B2203, JUN052026_01B2203; APR072025_02B2203, "
                       "MAR162026_02B2203) - the attorney reads it",
        # the line says what the guide reads of a non-artistic occasion, never that this one is - a line «read under
        # (h)(4)» would choose the comparable-evidence route for the attorney (K439n2 D2, D16)
        "trade-fair": "a trade fair or expo - " + _NON_ARTISTIC,
        "conference-or-talk": "a conference, a talk or a poster - " + _NON_ARTISTIC + "; a talk or a poster is read "
                              "under the scholarly-articles criterion too",
        "retail-or-hospitality": "a display at a shop, a restaurant, a hotel or another place of commerce - "
                                 + _NON_ARTISTIC,
        # AAO Jan032008_01B2203 p.10 (K439n2 L20): a private collection was read as no public showing
        "collection-display": "on view in a collection's galleries - when it was on view, and whether it was open to "
                              "the public, is the record's to show (the attorney reads it)",
        "online-showcase": "a showcase hosted on an online platform - what the platform is, and who chose the work, "
                           "is the attorney's reading",
        "other": "another kind of display - the attorney reads it",
        "unstated": "the kind of display is not stated - what it was is the attorney's reading"},
    # K439o (K439n2 D3): what the record IS - the organizer's own record (a catalogue, a program, a venue page,
    # a press release), a reviewer's record (a review), a document of a transaction (a loan, a sale, a contract),
    # a picture (an installation view), the client's own list. Each line names what the record does NOT show by itself
    "display-records": {
        # a proposal to show the work is not a record that it was shown
        "invitation": "an invitation to show the work - that the show opened, and when, is another record's to show",
        "acceptance": "a selection or an acceptance of the work - that the work was then shown is another record's "
                      "to show",
        # a press release carries its own date; the attorney reads it against the run's
        "press-release": "the venue's announcement - its own date reads beside the run: a release before the opening "
                         "announces the show, not that it opened (the attorney reads it)",
        # a venue letter is a writer's word; the register of letters holds it when it is a support statement
        "venue-letter": "a letter from the venue or the organizer - whether the venue's own records of the show "
                        "stand beside it is the attorney's reading",
        # AAO Jan032008_01B2203 p.10 (K439n2 L20): a private collection was read as no public showing
        "collection-record": "a collection's record speaks of the day it was read - a work not on view that day may "
                             "have been shown before, and a holding alone is not a public showing (AAO "
                             "Jan032008_01B2203 p.10) - when and where it was on view is another record's",
        # a review records someone's response to a display: it binds to a display, it is not a display of its own
        "review": "a review of a display - bank it on the display it describes (`--for`), never as a display of its "
                  "own; a review about the person is the published-material criterion's own anchor",
        # the client's own list: no record outside the client holds it until a venue's or the organizer's record does
        "own-list": "the client's own list - what it names rests on the client's word until a record of the venue or "
                    "the show holds it",
        # a transaction record: a loan, a consignment, a sale - the work changed hands, that it was shown is another's
        "loan-or-sale": "a loan, a consignment or a sale - that the work was shown, and when, is another record's "
                        "to show",
        # a booth or a hall rented by the exhibitor: the organizer's selection is the money paid, not the work
        "space-contract": "a contract for a booth or a space - who paid for the space is not who chose the work; "
                          "what the occasion was is the attorney's reading",
        # a picture: no text krokai checked, read on the image
        "installation-view": "a picture of the display - what it shows (the work, the wall text, a date) is read on "
                             "the image itself",
        "other": "another kind of record - the attorney reads it"},
    # K439o (K439n2 D5): what the venue IS; a trade expo, a conference and a shop take D2's line on non-artistic
    # occasions
    "display-venues": {
        "trade-expo": "a trade expo or convention - " + _NON_ARTISTIC,
        "conference": "a conference or symposium - " + _NON_ARTISTIC,
        "retail-or-hospitality": "a shop, a restaurant, a hotel or another place of commerce - " + _NON_ARTISTIC,
        "school-or-university": "a school, a university or a college venue - what it was under the regulation's "
                                "words is the attorney's reading",
        "company-own": "a space the business owns or controls - what it was under the regulation's words is the "
                       "attorney's reading",
        "online-platform": "an online platform - what the platform is, and who chose the work, is the attorney's "
                           "reading",
        "other": "another kind of venue - the attorney reads it",
        "unstated": "the kind of venue is not stated - what it was is the attorney's reading"},
    # K439o (K439n2 D5): how the venue's organizer stands to the person. A venue run by the person or the person's
    # employer is NOT independent of them - the words are for a person to read, never a verdict
    "organizer-ties": {
        "employer": "run by the person's employer - what the venue is under the regulation's words is the attorney's "
                    "reading",
        "self": "run by the person - what the venue is under the regulation's words is the attorney's reading",
        "other": "another tie - the attorney reads it"},
    # K439o (K439n2 D5): how the venue chose what to show - a line for a space the exhibitor pays for only: the
    # criterion's words ask for no jury or curator (K439n2 L6), so the other ways of choosing print no line
    "venue-selections": {
        "paid-space": "a space the exhibitor pays for (a booth, a rented hall) - who chose the work shown is the "
                      "attorney's reading"},
    # K439o (K439n2 D6): what the person's part in the displayed work was. The engine never reads whether the work is
    # the person's own work - it names the part, the attorney reads it
    "display-parts": {
        "team-member": "a team member - whether the work is the person's own work product is the attorney's reading",
        "curator": "the curator, not a maker of the work - whether the work is the person's own work product is the "
                   "attorney's reading",
        "company-exhibitor": "exhibited by the company, not by the person as its maker - whether the work is the "
                             "person's own work product is the attorney's reading",
        "maker": "a maker or co-maker - whether the work is the person's own work product is the attorney's reading",
        "unstated": "the person's part is not stated - whether the work is the person's own work product is the "
                    "attorney's reading"},
    # K439r (K439q2 D4): worded for both categories - the line prints under EB-1A and O-1A alike, so it names no guide
    "role-records": {
        # an offer or an invitation records a role proposed, not one held
        "offer": "an offer or invitation: whether the role was performed before filing is for the record to show",
        "own-statement": "the person's own words about the role"},
    "role-issuers": {
        # a founder or an officer signing for the organization is the person, not the organization's record of them
        "the-person": "issued or signed by the person (a founder or officer signing for the organization): who knew "
                      "the work and who could speak for the organization are the attorney's reading",
        "colleague": "not the organization's own record: who issued it, and what they knew of the role, is the "
                     "attorney's reading",
        "client-or-partner": "not the organization's own record: who issued it, and what they knew of the role, is "
                             "the attorney's reading"},
    "role-shows": {
        # the AAO decisions K439q2 re-opened read a title with no duties apart; the guide's address stays out of the
        # line because it prints under O-1A too
        "title-and-dates": "a title and dates with no duties: what the person did in the role, beyond its title, is "
                           "the attorney's reading"},
    "reputation-kinds": {
        # K439q2 L4 / L16: one decision's record set its funding beside what companies at that stage raise, another
        # held none
        "funding": "a funding figure: set it beside what organizations at that stage raise, if the record holds that "
                   "comparison - the attorney's reading"},
    # K439u2-b (K439t2 D3, D4): a figure resting on the person's own words or on a letter, and pay from a company the
    # person owns (AAO decisions K439t2 L4, L12) - the line names what the record is, never whether it counts
    "pay-records": {
        "own-statement": "the person's own words about the pay - the pay's own records (a tax form, a pay statement, "
                         "a contract) are what a person adds beside it",
        "letter": "a letter about the pay, not the pay's own record - a tax form, a pay statement or a contract is what "
                  "a person adds beside it"},
    "pay-from": {
        # K440o2b (K440n D4 b): the line names the two supports a person adds beside such a record
        "own-company": "paid by a company the person owns or controls (as stated) - who set the pay is the record's "
                       "question; the company's record of who owns it and who set the pay, and the bank statements "
                       "behind each amount, are what a person adds beside it (support kinds ownership, "
                       "bank-statement)"},
    # K439x2b (K439w D9, K439x2 E3): a work that is not a film, a recording, a stage show, a concert, a tour or a
    # broadcast - the AAO read a game's sales as outside the performing arts (APR162026_03B2203)
    "success-kinds": {
        "other": "(x) reads \"in the performing arts\" (8 C.F.R. § 204.5(h)(3)(x)) - what the work is is the attorney's "
                 "reading (AAO APR162026_03B2203)"},
    # K439x2b (K439w D3, K439x2 E4): a figure that is not a box office receipt or a sale - the line names what it
    # counts, never whether it counts
    "success-measures": {
        "streams": "streams, not sales - the AAO looks for monetary transactions akin to the sale of tickets or "
                   "recordings (APR112025_02B2203); how they read under (x) is the attorney's reading",
        "views": "views, not sales - the AAO looks for monetary transactions akin to the sale of tickets or recordings "
                 "(APR112025_02B2203); how they read under (x) is the attorney's reading",
        "certification": "a certification, counted by the certifying body's own rules (which may count streams) - bank "
                         "the rules of the award's year; what it shows of the sales is the attorney's reading",
        "rank": "a rank, not a volume of sales or receipts - what it shows of the work's sales is the attorney's reading",
        "ratings": "ratings or viewers - (x) names box office receipts and sales; how they read is the attorney's reading",
        "attendance": "attendance, not tickets sold or receipts - what it shows of the sales is the attorney's reading",
        "own-receipts": "the person's own receipts (a royalty, a share, a fee, a guarantee), not the volume of the work's "
                        "sales or receipts - pay for services is read under (h)(3)(ix) (AAO MAR232026_01B2203 fn 5, "
                        "NOV262024_07B2203); the attorney's reading",
        "other": "a figure of another kind - what it counts is the attorney's reading"},
    # K439x2b (K439w D4, K439x2 E5): a production's or a group's figure (AAO MAR252026_04B2203: the guide looks to the
    # person's own commercial success)
    "figure-whose": {
        "a-group": "the figure is the group's - how it reflects the person's own success is the attorney's reading (6 "
                   "USCIS-PM F.2(B)(1): the person's commercial success; AAO MAR252026_04B2203)",
        "the-production": "the figure is the production's - how it reflects the person's own success is the attorney's "
                          "reading (6 USCIS-PM F.2(B)(1): the person's commercial success; AAO MAR252026_04B2203)",
        "unknown": "whose figure it is is not stated - the attorney's reading"},
    # K439x2b (K439w D5, K439x2 E6): a figure the person or a party to the work reported
    "figure-sources": {
        "the-person": "reported by the person - whether a record from someone else holds the figure is the attorney's "
                      "reading",
        "a-party": "reported by a party to the work (a distributor, a label, a producer, a promoter, a venue) - whether "
                   "a record from someone else holds the figure is the attorney's reading"},
    # K439x2b (K439x2 E8): the person's part shown by a letter, or by a record of another kind
    "part-records": {
        "letter": "a letter about the person's part, not the work's own record - credits, billing, a contract or a "
                  "program is what a person adds beside it",
        "other": "a record of another kind - what it shows of the person's part is the attorney's reading"},
    # K440i (K440h D2): a job the person states was part-time - the letters AAO decisions read for (k)(3)(ii)(B) were
    # weighed on whether they say the work was full-time (MAR282025_06B5203, FEB252025_05B5203, re-opened by K440h)
    "time-bases": {
        "part-time": "8 C.F.R. § 204.5(k)(3)(ii)(B) speaks of full-time experience - which periods count is the "
                     "attorney's reading"},
    # K440u (K440t D1): a giver's kind is a person's statement (a vocabulary is never looked for in the slice) - each
    # value reads what the giver's own record states of itself; «other» names the criterion's kinds by its address
    "giver-kinds": {
        "peers": "stated as the person's peers - who they are in the industry or field, as their own records state, "
                 "and whether their recognition is the criterion's, is the attorney's reading",
        "governmental-entity": "stated as a governmental entity - what the body's own record states of itself, and "
                               "whether its recognition is the criterion's, is the attorney's reading",
        "professional-organization": "stated as a professional organization - what its own record states of itself "
                                     "(whom it admits, the field it serves), and whether its recognition is the "
                                     "criterion's, is the attorney's reading",
        "business-organization": "stated as a business organization - what its own record states of itself, and what "
                                 "it is to the person (its relation), is the attorney's reading",
        "other": "another kind of giver - 8 C.F.R. § 204.5(k)(3)(ii)(F) names peers, governmental entities, and "
                 "professional or business organizations; what this giver is, is the attorney's reading"},
    # K440u (K440t D3): a recognition's record - an award and a certificate read no line; 6 USCIS-PM F.5(B)(2) weighs
    # formal recognition contemporaneous with the claimed contributions and achievements beside letters prepared for
    # the petition (the guide's sentence, read in krokai's copy of 2026-12-27); AAO SEP112026_01B5203: media articles
    # that do not mention the petitioner by name; JAN212026_09B5203: certificates of appreciation whose significance
    # was not explained
    "recognition-records": {
        "appreciation": "thanks for a service, a project or a donation - what achievement and what contribution to "
                        "the industry or field it recognizes is the attorney's reading",
        "letter": "a letter about the person - whether it was written at the time of the achievement or for the "
                  "petition is the attorney's reading (6 USCIS-PM F.5(B)(2) sets formal recognition made at the time "
                  "beside letters prepared for the petition)",
        "article": "an article about the person or the work - who wrote it, whether it names the person, and what "
                   "recognition by whom it records is the attorney's reading",
        "grant-or-fellowship": "funding for work - what it recognizes of work already done is the attorney's reading",
        "invitation": "an invitation to speak, judge or join - what it recognizes, and whether the person took it up, "
                      "is the attorney's reading",
        "other": "a record of another kind - what it shows of a recognition is the attorney's reading"},
    # K440x2 (K440w D2, D7): a record offered after the petition - the AAO read some later descriptions as a material
    # change (MAR252025_09B5203, SEP292025_07B5203) and some as a clarification (JUL152025_01B5203), read 2026-12-28
    "filing-stages": {
        "rfe-response": "offered in a response to a request for evidence - whether it clarifies the endeavor as filed "
                        "or describes another is the attorney's reading (Matter of Izummi, 22 I&N Dec. 169, 175-76; "
                        "eligibility at filing: 8 C.F.R. § 103.2(b)(1), (b)(12))",
        "appeal-or-motion": "offered on an appeal or a motion - what the record held when the petition was decided, and "
                            "what may be read at this stage, is the attorney's reading",
        "not-filed": "not filed with the petition - whether it goes in, and as which description of the endeavor, is "
                     "the attorney's reading"},
    # K440x2 (K440w D5, D6): a writer's kind is a person's statement - the guide sets out the role of interested
    # government agencies and quasi-governmental entities (6 USCIS-PM F.5(D)(5), the heading of krokai's copy)
    "writer-kinds": {
        "governmental": "stated as a government agency - 6 USCIS-PM F.5(D)(5) sets out the role of interested agencies; "
                        "what the record commits to, and whether it is offered under another criterion too, is the "
                        "attorney's reading",
        "quasi-governmental": "stated as a quasi-governmental entity - 6 USCIS-PM F.5(D)(5) sets out the role of such "
                              "entities; what the record commits to is the attorney's reading",
        "the-person-or-own-company": "stated as the person or the person's own company - what it says of the endeavor "
                                     "rests on the person's own word; what records of others show is the attorney's "
                                     "reading"},
    # K440z7 (K440z6 D3): each factor of the third prong with the addresses that read it - one line per record banked
    # under it, as a filing stage prints; «other» is no factor of the guide and prints nothing
    "waiver-factors": {v: "read under this factor at %s - what the record shows of it is the attorney's reading" % at
                       for v, at in WAIVER_AT.items()}}
# K440z4 (K440z3 record §5.1, ledger E-1648): a record of the person's position (an anchor with a «position-factors»
# attribute, `_positions`) reads its writer-kinds line about the person - the first prong's line speaks of the endeavor.
# Measured on K440z3's sample m2y at 808f2c1: D-12, D-16 and D-18 printed «what it says of the endeavor» under prong 2
POSITION_READ = {("writer-kinds", "the-person-or-own-company"):
                 "stated as the person or the person's own company - what it says of the person rests on the person's "
                 "own word; what records of others show is the attorney's reading"}
# K440z7 (K440z6 D13, ledger E-1648): a record offered on the waiver reads its own words - neither the endeavor (the
# first prong's) nor the person (the second's): an ownership or payroll record of the own company speaks of both
WAIVER_READ = {("writer-kinds", "the-person-or-own-company"):
               "stated as the person or the person's own company - what it says rests on the person's own word; what "
               "records of others show is the attorney's reading"}
# K440z7 (K440z6 D8, D13): what the factors and commitment lines read, per factor vocabulary (the vocabulary's presence
# carries the place - no line branches on a slot id): the values that are no factor of the guide («skip»), the address
# the factors line names, each factor's own addresses («at», after a factor no record is under), the values whose
# records the commitment line sets side by side, that line's noun and its address. Before K440z7 both lines were wired
# to position-factors, «interest-or-support» and (D)(6) - reusing them for the third prong was engine work (E-1648)
FACTOR_READ = {
    "position-factors": {"read": POSITION_READ, "skip": ("other",), "address": "6 USCIS-PM F.5(D)(3)", "at": {},
                         "support": ("interest-or-support",), "noun": "the records of interest or support",
                         "commit": "6 USCIS-PM F.5(D)(6)"},
    # (D)(3) speaks of a shortage of workers apart from the factors; (D)(5)'s last paragraph of an agency's letter on
    # the urgency of the work or its benefit even if U.S. workers are available
    "waiver-factors": {"read": WAIVER_READ, "skip": ("worker-shortage", "other"),
                       "address": "6 USCIS-PM F.5(D)(3), (D)(4)", "at": WAIVER_AT,
                       "support": ("benefit-if-workers-available", "urgency"),
                       "noun": "the records read under benefit-if-workers-available or urgency, or banked with a "
                               "commitment,", "commit": "6 USCIS-PM F.5(D)(5)",
                       # K440z7b (K440z6 D8): the value the «alone» check reads every record under, and the factor and
                       # record kind the «certification» check sets side by side - (D)(3)'s sentence on a labor shortage
                       # in the person's occupation by itself; its factor on a labor certification impractical to obtain
                       # and its sentence on an employer that has applied or could apply to DOL for one (K440z6's copy)
                       "alone": "worker-shortage", "cert": ("impracticality", "labor-certification")}}
CHECKS = ("covers", "one-measure", "independent",   # + always on: the empty slot, the orphan name, the translation
          # K439c4 (K439b D5 e-f): an anchor's own - the day it is dated against the petition's received day, and a
          # fact sliced from a support statement a person registered; the caller reads both (this layer reads neither)
          "before-filing", "rests-on-letter",
          # K439e (K439d D12, Codex P8): a companion bound by fact whose facts are PARTS of one document - a membership's
          # rules banked from their title page (the edition) and from their article on that level (what it requires,
          # who judges): its needed values are read across the facts of each anchor. Measured on two such parts: one
          # «not banked» line per part, each naming what the other part held
          "parts",
          # K439e2 (K439d D5 d-e): a companion bound by fact set beside its anchor - the rules' period against the
          # membership's admission day (bylaws amended after the person was admitted read clean before), and the rules'
          # level beside the membership's (the Member level's rules filed for a Fellow); each a 🟡 line, never a verdict
          "in-force", "same-level",
          # K439g (K439f D4): a companion keyed by name set beside its anchors - each figure's measure against the
          # medium of the items it serves (MEDIA_OF); a 🟡 line naming the figure and the items, never a verdict
          "fits-medium",
          # K439g2 (K439f D6): an anchor's leads, each a name match or a shared run to read, never a verdict - its
          # byline against casefile.json «beneficiary», its exhibit's text against the other anchors' (the letters'
          # long-run detector), a web item's capture record. Measured on sample 08 at b14a549: the beneficiary's own
          # column, a reprint of another outlet's story and a page saved by hand all read with no line
          "byline", "same-text", "captured",
          # K439k (K439j D10): a companion bound by fact set beside each anchor - every fact of it a letter (a support
          # statement a person registered, or a vocabulary value «letter»): AAO MAR262026_02B2203 p.7 gives solicited
          # letters less weight than preexisting, independent evidence; the guides ask letters to be corroborated
          "letters-only",
          # K439k3 (K439k2 D3): a count bound by fact with nothing set beside it - F.2(B)(1) [130] «highly cited
          # relative to others' work in that field», M.4 [121] «relative to other works in that field». Measured on
          # sample 08 at 1eba390: A-4's 212 citations, set beside no field's figure, read no line about it
          "compared",
          # K439m2 (K439l2 D8): an anchor's author beside casefile.json «beneficiary» - the other way round from «byline»:
          # silent on a whole match, a 🟡 line when a word matches only as its initial, the name stands in another
          # script, no word of it stands there or no author is banked (M.4: «the beneficiary must be a listed author»).
          # Measured on a copy of sample 08 at cc354ee: A-5's «A. Sample» among fourteen authors, A-6's «А. Сэмпл» and a
          # co-author banked as the author all read with no line. K439o2 (K439n2 D8): a display's printed credit too -
          # the guide's first step-one question (whether the work displayed is the person's work product); measured on
          # a copy of sample 08 at f21f8b6: a company's credit, a team's and one in another script read with no line
          "listed",
          # K439o2 (K439n2 D10): two anchors whose venue names fold to one and whose runs overlap, or whose works fold to
          # one - a 🟡 lead per pair, never a verdict. Measured on sample 08 at f21f8b6: a review banked as a second
          # display (A-1 + A-10) and one work in a show and in a collection (A-2 + A-7) read as four displays
          "same-show",
          # K439r2 (K439q2 D7): two anchors whose organization names fold to one (case, punctuation and a company
          # suffix aside) and whose since..until overlap - a 🟡 lead per pair, never a merge. Measured on a copy of
          # sample 08 at f392be4: one role banked at «Example Robotics Inc.» (A-1, A-2) and at «Example Robotics» (A-12)
          # read as three roles under two organizations, with no line
          "same-role",
          # K439r2 (K439q2 D8): a companion keyed by name set beside each anchor's unit - a role for a division whose
          # organization's reputation facts speak of no such unit; never a verdict on which reputation counts.
          # Measured on the same copy: a role for «Example Robotics Lab» beside a university ranking that names no unit
          # read with no line
          "same-unit",
          # K439x2b (K439w D6 / D11, K439x2 E10): a comparison record bound by fact set beside each record it names -
          # its measure, period, territory and currency (read from both slices by the caller) beside the record's: what
          # differs or is not stated, never which figure is larger
          "same-measure",
          # K439x2b (K439w D7, K439x2 E11): records whose works fold to one title and whose measure is the same - one
          # 🟡 lead per work, never a merge. Measured on the K439w sample: one film's box office banked from a weekly
          # table, a distributor's letter, a trade article and a foreign certificate read as four successes, with no line
          "same-work",
          # K439z3b (K439z3 E4, K439z D5): a piece of comparable evidence beside the criterion it stands in for - a
          # value that is no criterion of the category is named, and a 🟡 lead when that criterion's own anchor slot
          # holds facts too (F.2 asks first whether the criteria readily apply to the occupation, then whether the
          # evidence is truly comparable; M.4 asks why the criterion is not readily applicable): read both, never a
          # verdict on whether it readily applies
          "stands-in",
          # K440c2 (K440b D2): a credential evaluation bound by fact to the degree - one that joins several credentials,
          # or education and experience, into one degree is named; the U.S. degree it names is printed beside the
          # programme's length as the degree's record prints it. Measured on K440a's sample: the evaluation that joins
          # a three-year bachelor's and a one-year diploma read with no line
          "joins",
          # K440c2 (K440b D3): the jobs bound by fact to the degree, from their dates only - a period starting before
          # the conferral date (and on or after a provisional date: 6 USCIS-PM F.5 footnote 8), a job resting on the
          # client's own statement, no schedule or no duties banked, two periods overlapping. Measured on the same
          # sample: a job from 2016-09 under a degree conferred 2017-03-01 read with no line
          "after-degree",
          # K440c7 (K440c6 §5, L3): the degree's provisional certificate or results notice, banked from its own slice
          # as a companion of the degree - where one is banked, the job lines and the degree's date lines read ITS
          # date (`_provisional`), not the degree's «provisional» attribute. Measured on main 624d9f0 (K440a's sample
          # m2): the certificate A-1 could not be banked as the degree's (exit 2), and the date that decides whether a
          # job before the conferral counts (6 USCIS-PM F.5 footnote 8) read «rests on your word», sliced from the
          # degree certificate, which does not print it
          "provisional-date",
          # K440f (K440e D1): an anchor read with another criterion's anchor that carries the check too - two facts
          # banked from one slice of one exhibit, one in each, are named as one document banked twice, with the comma
          # list that banks it once. Measured on K440d's sample m2: one diploma banked as the base's degree (F-001)
          # and as the academic record (F-002), under two date keys, read as two unrelated facts with no line
          "one-document",
          # K440f (K440e D4): two anchors whose institution names fold to one and whose award names are the same - one
          # 🟡 lead per pair: one award in two documents (a diploma and its transcript) reads as two awards; a
          # transcript is its award's companion. Measured on the same sample: a diploma and its transcript banked as
          # two credentials read with no line
          "same-award",
          # K440i (K440h D1, D2, D6): the anchor's facts are jobs - the base job's lines without its degree (the client's
          # own statement, no schedule or time basis, no duties, two periods overlapping; a period past the received day
          # read as work), a schedule with no time basis, and each job's letter beside the letters register. Measured
          # on K440g's sample m2 at e3296f9: a part-time job, a job with no duties, a client's letter and four writers
          # nobody recorded read as values only, while the base printed these lines on the same letters
          "jobs",
          # K440l2 (K440k D6): an anchor's slice read for the words of other kinds of documents (KIND_WORDS) - a course,
          # a business, a permit, a card or pass, an access authorization - one 🟡 lead per fact, never a refusal.
          # Measured on K440k's sample m2 at 37ea424: a 24-hour online course (C-5) and a license «to operate a
          # business» (C-6) stood in the license slot with no line
          "kind-words",
          # K440l2 (K440k D7): an anchor set beside the anchors of other criteria that carry one-document - one document
          # banked in both (one fact, or two facts of one slice) is named in BOTH statuses, with no comma-list advice.
          # Measured on the same sample: a diploma banked as an academic record (F-001) and as a license (F-002) read
          # with no line in either status
          "two-criteria",
          # K440r2 (K440q D6): a membership's slices - the anchor's and the association companion's - read for the words
          # of other kinds of bodies (BODY_WORDS): a union, a trade or industry association, a licensing or registration
          # body, a body open to anyone - one 🟡 lead per fact, never a refusal. Measured on K440p's NIW sample at
          # 535f8e2: a registration with a regional engineering council (F-006) and a network open to «enthusiasts»
          # (F-003) stood in the membership slot with no line
          "body-words",
          # K440x2 (K440w D2): an anchor whose facts are statements of one proposed endeavor - more than one banked is
          # listed in date order with each one's date, stage and «through»; two «through» values that differ are both
          # named. Measured on K440v's sample: the person's statement and a later response describing another endeavor
          # stood under the first prong with no line - whether they state one endeavor is the attorney's reading
          "statements",
          # K440x2 (K440w D4): a companion bound by fact whose records each name who stands to gain - every record of
          # one anchor naming only a company or its clients is named with the values (6 USCIS-PM F.5(D)(3))
          "gains",
          # K440x2 (K440w D5): a companion bound by fact - a record from the person's own side (a business plan, the
          # petitioner's or the employer's own record, the person or the person's own company as its writer) whose
          # slice prints figures is named with them: the figures rest on the person's own document
          "own-figures",
          # K440z4 (K440z D3): the second prong's anchor - the records of the person's position - read four ways, each a
          # reading line with its address, never a verdict. «factors»: a factor of 6 USCIS-PM F.5(D)(3) no banked record
          # is read under (JAN292026_01B5203 and MAR302026_04B5203 read the factors one by one); «role»: a record of the
          # person's success, plan or progress with no part of the person's own banked (MAR302026_04B5203: the record
          # «is not specific nor sufficiently detailed ... to evaluate the Petitioner's specific contributions»);
          # «commitment»: the records of interest or support side by side with what each commits to, unranked
          # (AUG112026_02B5203: letters offering no firm commitment); «conditions»: a condition clause in a record's
          # own slice, one naming the petition or an immigration step apart. Measured on K440z3's sample m2y at
          # 808f2c1: D-15's term sheet «subject to the approval of the founder's immigrant petition» printed no line
          "factors", "role", "commitment", "conditions",
          # K440z7b (K440z6 D5, D8): the third prong's three traps the read found in AAO decisions and in both outside
          # answers, each a reading line with its address, never a weighing. «alone»: every record banked under a
          # shortage of workers (6 USCIS-PM F.5(D)(3) speaks of that evidence by itself); «certification»: the records
          # read under impracticality beside a labor certification banked in the same slot; «places»: the places the
          # records name beside the first prong's «where», each in its own words. Measured on K440z7's sample m2w at
          # 1716b76: a labor certification another employer filed (D-30) and two records read under impracticality
          # (D-20, D-26) stood in one slot with no line, and a designation of Example Township beside an endeavor in
          # Dayton, Ohio printed no line
          "alone", "certification", "places")
WEB_MEDIA = ("online", "social-post")          # K439g2: an item read on a web page - its address and day matter
# K439o2 (K439n2 D9): the web values of each vocabulary «captured» reads on an anchor - an online showcase and a venue's
# own web page of a show are read on a web page as an online article is (the AAO reads gallery websites:
# DEC122024_03B2203 p.4). Measured on a copy of sample 08 at f21f8b6: A-4's online showcase read with no line
WEB_VALUES = {"published-media": WEB_MEDIA, "display-kinds": ("online-showcase",), "display-records": ("venue-page",)}
FULL = "a full English language translation"   # K439g2: 8 C.F.R. § 103.2(b)(3)'s words (`translations.RULE` holds them)
# K439c4: the rule's address beside the filed-day line (the law's words live in the bank). Read live 2026-12-24: (b)(1)
# eligibility at the time of filing, (b)(12) evidence in a response to a request for evidence must establish eligibility
# at the time the benefit request was filed - so the petition's own received day is the one, never a response's.
FILED_AT = "eligibility at filing: 8 C.F.R. § 103.2(b)(1), (b)(12)"
KINDS = ("anchor", "companion")
ATTR_RE = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
# K377 §2.3 set 6 («a fact is one short slice»); K439c2: the award's record names its award, grantor, date and what it
# was given for in one sentence, and the two postures (recipient, result) and the language are never slice-tested -
# 7 keeps the slice short (K439b D4; field and prize money are asked in the question, never sliced). K439x2b (K439x2
# E1): the record of a work's figure names its work, kind, measure, period, territory, whose figure it is, who
# reported it and its language - kind, whose and who are postures (vocabularies with no slice words, never
# slice-tested), so the slice stays as short as 7 kept it. K440x2 (the K440x record §4.1, option (a)): the first prong's
# importance record names its writer, the place it covers, its date, what it is, who gains, when it was offered and its
# language, and the writer's kind and its relation to the person - five postures, never slice-tested (a writer companion
# keyed by a companion's attribute is outside K377's grammar), so the slice stays as short as 7 kept it
MAX_ATTRS = 9
# the keys the bank writes itself: an attribute whose line name equals one would be read as it (read_bank lowercases)
RESERVED = ("exhibit", "file", "sha256", "page", "text layer", "sliced", "side", "criterion", "slot", "for")
# 🔴 K377 (decision §2.7; 9 of 13 K372 answers raised UPL): words that characterize evidence - the attorney's decision.
STOP_WORDS = ("meets", "meet", "qualifies", "qualify", "sufficient", "satisfies", "satisfy", "proves", "establishes",
              "eligible", "outstanding", "major", "significant", "leading", "critical", "distinguished", "recognized as",
              "national", "nationally", "international", "internationally", "prestigious", "renowned", "acclaimed")
_STOP_RX = re.compile(r"(?<![a-z])(%s)(?![a-z])" % "|".join(re.escape(w) for w in STOP_WORDS))
PRESENCE = ("presence, never adequacy - krokai lists what holds each slot; whether the evidence carries the criterion "
            "is the attorney's decision")
TOOL_LINE = "the tool: each value is found in its slice or named as resting on your word"
_LEGACY = {
    "item": {"kind": "anchor", "attrs": [
        {"id": "source", "type": "text", "need": True, "noun": "outlet"},
        {"id": "title", "type": "text", "need": True}, {"id": "date", "type": "date", "need": True},
        {"id": "author", "type": "text", "need": True}, {"id": "language", "type": "lang"}]},
    "context": {"kind": "companion", "per": "source", "checks": ["covers", "one-measure", "independent"], "attrs": [
        {"id": "measure", "type": "vocab", "vocab": "measures", "need": True}, {"id": "period", "type": "period"},
        {"id": "source-kind", "type": "vocab", "vocab": "source-kinds"},
        {"id": "relation", "type": "vocab", "vocab": "relations", "need": True}]}}
_PLACE_RX = re.compile(r"\{([a-z][a-z0-9-]*)\}")


def line_name(aid):
    """An attribute id as its bank line names it: «source-kind» -> «Source kind» (K376's lines, `_FIELD_RE` reads no
    hyphen - K377 C2)."""
    n = aid.replace("-", " ")
    return n[:1].upper() + n[1:]


def _key(aid):
    return aid.replace("-", " ")                  # read_bank's lowercased key of the line


def _normal(s):
    """One slot of the data in K377's grammar - K376's `side: item|context` read as anchor / companion; None when the
    slot is neither."""
    if not isinstance(s, dict):
        return None
    d = dict(s)
    side = s.get("side")
    if not s.get("kind") and side in SIDES:
        base = _LEGACY[side]
        d["kind"] = base["kind"]
        if "attrs" not in s:
            at = [dict(x) for x in base["attrs"]]
            if side == "item" and isinstance(s.get("needs"), list):
                for x in at:
                    if x["id"] in ("title", "date", "author"):
                        x["need"] = x["id"] in s["needs"]
            d["attrs"] = at
        if side == "context":
            d.setdefault("per", base["per"])
            d.setdefault("checks", list(base["checks"]))
        d.setdefault("legacy", {"side": side})
    if d.get("kind") not in KINDS:
        return None
    d["attrs"] = [a for a in d.get("attrs") or () if isinstance(a, dict)]
    d["checks"] = list(d.get("checks") or ())
    return d


ONE_TIME = "one-time"
COMPARABLE = "comparable"
# 🔴 K440c2 (K440b D10): the base - EB-2's degree (8 C.F.R. § 204.5(k)(3)(i)) - was a structural id with addresses and
# no evidence slots: `petition status base` printed «krokai's data has no slots for it yet» on a sample whose degree
# came in two certificates, joined to a second credential by an evaluation, with a job starting between the two dates.
# Its slots and protocol live on the FIRST entry of «base», beside the regulation's address, as comparable's do.
BASE = "base"
# the base's name in every view (`criteria.ids`, `status`, the map) - its first entry's own label names the regulation's
# paragraph («Advanced degree»), so the slot block's first line read another name than the protocol's title (k267)
BASE_LABEL = "Base eligibility"


def _crit(cat, crit_id):
    """The data that holds a criterion's slots: its entry of «criteria», or - for «one-time» - `threshold.one_time`.
    🔴 K439c6 (K439b D9): a single award of the regulation's second sentence (8 C.F.R. § 204.5(h)(3); O-1A's
    (o)(3)(iii)(A)) had nowhere to hold its evidence but criterion (i), counted there as one of three. Its slots live
    beside its address and never count toward «at_least» (`criteria._threshold` counts the criteria group only).
    K439z3b (K439z3 E2): «comparable» - the first entry of the category's «comparable» group (the regulation's
    address), where comparable evidence's slots live; never counted toward «at_least» either (the count line names
    it apart, `criteria._threshold`)."""
    if crit_id == ONE_TIME:
        th = (cat or {}).get("threshold")
        one = th.get("one_time") if isinstance(th, dict) else None
        return one if isinstance(one, dict) else None
    if crit_id in (COMPARABLE, BASE):                  # K440c2: the base the same way - its group's first entry
        g = (cat or {}).get(crit_id)
        first = g[0] if isinstance(g, list) and g else None
        return first if isinstance(first, dict) else None
    if isinstance(crit_id, str) and _PRONG_ID.match(crit_id):     # K440x: a prong's own item (`_prong_items`)
        return next((it for it in _prong_items(cat) if it.get("id") == crit_id), None)
    return next((c for c in (cat or {}).get("criteria") or () if isinstance(c, dict) and c.get("id") == crit_id), None)


# 🔴 K440x (decision K440w D1): Matter of Dhanasar's first prong «focuses on the specific endeavor that the foreign
# national proposes to undertake» (26 I&N Dec. at 889) - it reads ONE thing, the endeavor, which an anchor can hold; K377c
# decision 1 («the prongs take no slots»: a prong is weighed from several kinds of evidence) stands for the second and
# third. Measured on K440v's invented sample (an endeavor stated four ways, a sector report that never names it, an
# agency's conditional letter, an expert's letter stating the conclusion, one company's letter of intent for its own
# clients, an article after filing, a later different endeavor): `petition status prong-1` printed «krokai's data has no
# slots for it yet» and nothing on any of them, and the letters register saw none of the three letters. A prong's slots
# and protocol live on its own item of `prongs.items`, beside its id and label; a file written before K377c (bare
# `prongs.labels`) carries none.
_PRONG_ID = re.compile(r"prong-\d{1,2}$")


def _prong_items(cat):
    """The dict items of the category's `prongs.items`, in the file's order ([] for none, or for a pre-K377c file)."""
    pr = (cat or {}).get("prongs")
    its = pr.get("items") if isinstance(pr, dict) else None
    return [it for it in its if isinstance(it, dict)] if isinstance(its, list) else []


def holders(cat):
    """[(id, data)] of every place that may hold slots, in the order the questionnaire and the request list ask them:
    the criteria, then the one-time route when its data carries slots (K439c6), then comparable evidence when its
    first entry carries slots (K439z3b: asked last - «only if your attorney asks») - the one walk the readers share.
    K440c2: the base FIRST when its first entry carries slots - the degree is what the officer reads before any
    criterion (6 USCIS-PM F.5: the classification, then the waiver), so the questionnaire and the request list ask it
    first. K440x: a prong whose own item carries slots, after the criteria and the one-time route."""
    base = _crit(cat, BASE)
    out = [(BASE, base)] if base is not None and "slots" in base else []
    out += [(c["id"], c) for c in (cat or {}).get("criteria") or () if isinstance(c, dict) and c.get("id")]
    one = _crit(cat, ONE_TIME)
    if one is not None and "slots" in one:
        out.append((ONE_TIME, one))
    # K440x (K440w D1): a prong whose item carries slots, after the criteria - the classification is read before the
    # waiver (6 USCIS-PM F.5(D)) - and before comparable evidence, which is asked last («only if your attorney asks»)
    out += [(it["id"], it) for it in _prong_items(cat) if it.get("id") and "slots" in it]
    cmp_ = _crit(cat, COMPARABLE)
    if cmp_ is not None and "slots" in cmp_:
        out.append((COMPARABLE, cmp_))
    return out


def criterion_ids(cat):
    """K439z3b (K439z3 E1): the ids of the category's «criteria» group - the values of a «criterion» attribute; never
    the one-time route or a structural id."""
    return [c["id"] for c in (cat or {}).get("criteria") or () if isinstance(c, dict) and c.get("id")]


def slots_of(cat, crit_id):
    """The criterion's slots from the category data ([] when it has none), each in K377's grammar (`_normal`).
    K439z3b (K439z3 E1): an attribute of type «criterion» is a COPY carrying «values» - the category's criterion ids
    (`_normal` keeps the data's own attribute dicts: writing into them would change the loaded category)."""
    c = _crit(cat, crit_id)
    out = [n for n in (_normal(s) for s in (c or {}).get("slots") or ()) if n] if c else []
    if any(a.get("type") == "criterion" for n in out for a in n["attrs"]):
        ids = criterion_ids(cat)
        for n in out:
            n["attrs"] = [dict(a, values=list(ids)) if a.get("type") == "criterion" else a for a in n["attrs"]]
    if c and c.get("compares"):
        # K439u2-b (K439u2 P3): a salary criterion's anchor is the own side's record - its fact IS the own side, so
        # its command carries --side own and the readers set the side's lines beside the slot's
        for n in out:
            if n["kind"] == "anchor":
                n["own_side"] = True
    return out


# K440c5 (K440b D4, K440c4 §3): a companion bound to NOTHING - `"per": "matter"`, asked once in the matter whatever its
# anchors hold, never --for, never a name. The EB-2 NIW base's one anchor is the degree, while the source on the
# occupation's entry requirement is one per petition: 6 USCIS-PM F.5(D)(1) reads the general requirements to enter the
# occupation, never one person's credentials (read live 2026-12-27). Bound to the degree, it was asked once per degree;
# measured on K440a's sample at b0b3677, its page (A-11) could be banked in no slot of the base at all.
MATTER = "matter"


def anchor_of(slots):
    return next((s for s in slots if s["kind"] == "anchor"), None)


def bind_of(slot, anchor):
    """The anchor attribute a companion binds by NAME, or None (bound by fact, bound to nothing, or an anchor)."""
    per = slot.get("per")
    if slot["kind"] != "companion" or not per or per in ("anchor", MATTER) or not anchor:
        return None
    return next((a for a in anchor["attrs"] if a["id"] == per), None)


def attrs_of(slot, anchor):
    """The attributes a fact in this slot carries: a by-name companion carries the anchor's name attribute first."""
    b = bind_of(slot, anchor)
    return ([b] if b else []) + [a for a in slot["attrs"] if not b or a["id"] != b["id"]]


# ============================================================================================ the slice test, per type
def _ends(v):
    s = (v or "").strip()
    m = _YEARS_RE.match(s)
    return [m.group(1), m.group(2)] if m else ([p.strip() for p in s.split("..", 1)] if ".." in s else [s])


def _range_rx(ends):
    """K439o (K439n2 D11): a range of two YYYY-MM-DD ends inside one year, as printed on a run: «March 3 - April 15,
    2022», «March 3-15, 2022», «3-15 March 2022», «3 March - 15 April 2022». A hyphen or an en dash; whitespace or
    none; English month names only (`_MONTHS` is `calendar.month_name`, locale-independent English). A Russian or
    another non-English date is not matched here: at main the single-day path does not read non-English names either -
    extending ranges without extending single days would break the engine's language rule. Year-only or month-only
    ends -> no forms, the per-end loop runs instead (a span of several years or months is never one run on a page).
    Measured on sample 08 of unit 7 (invented exhibits): five runs printed in these forms read as resting on the user's
    word before K439o; a run across two years prints both ends whole and the per-end loop reads it; a Russian run
    («5-25 мая 2019 г.») stays unread, as a Russian day does"""
    if len(ends) != 2:
        return []
    a, b = _ONE_RE.match(ends[0]), _ONE_RE.match(ends[1])
    if not (a and b and a.group(2) and a.group(3) and b.group(2) and b.group(3) and a.group(1) == b.group(1)):
        return []
    y, m1, d1, m2, d2 = a.group(1), int(a.group(2)), int(a.group(3)), int(b.group(2)), int(b.group(3))
    mo1, mo2 = _MONTHS[m1 - 1], _MONTHS[m2 - 1]
    sep = r"\s*[-–]\s*"                         # hyphen or en dash, optional spaces
    yr = r"(?:,\s*|\s+)%s(?!\d)" % y                 # «, 2022» or « 2022» after the day (not 2022x)
    if m1 == m2:                                     # «March 3-15, 2022», «3-15 March 2022»
        return [r"\b%s\s+%d%s%d%s" % (mo1, d1, sep, d2, yr),
                r"(?<!\d)%d%s%d\s+%s%s" % (d1, sep, d2, mo1, yr)]
    return [r"\b%s\s+%d%s%s\s+%d%s" % (mo1, d1, sep, mo2, d2, yr),              # «March 3 - April 15, 2022»
            r"(?<!\d)%d\s+%s%s%d\s+%s%s" % (d1, mo1, sep, d2, mo2, yr)]         # «3 March - 15 April 2022»


def find(attr, value, sl):
    """(True | False | None, the words found): is the declared value in the slice - None when its type cannot be held
    (a language, a vocabulary with no per-value words, a NAME that joins facts: a label, never a claim of the copy).
    K439o (K439n2 D11): a `period` whose two ends are days in one year is also looked for as the run those days print
    - one match of «March 3 - April 15, 2022» (and three other forms) counts for both ends."""
    t, v = attr.get("type"), (value or "").strip()
    # K439z3b (K439z3 E1): a «criterion» value is a person's statement of which criterion the evidence stands in for -
    # no slice prints a criterion id, so it is never looked for (it would read «not in its slice» on every fact)
    if not v or t in ("lang", "criterion") or attr.get("noun"):
        return None, ""
    text = _fold(sl)
    if t == "text":
        m = re.search(r"(?<!\w)%s(?!\w)" % re.escape(_fold(v)), text)
        return m is not None, m.group(0) if m else ""
    if t in ("date", "period"):
        if t == "period":
            ends = _ends(v)
            forms = _range_rx(ends)
            for rx in forms:
                m = re.search(rx, text, re.IGNORECASE)
                if m:
                    return True, m.group(0)
        got = []
        for p in ([v] if t == "date" else _ends(v)):
            m = next((x for x in (re.search(rx, text) for rx in _date_rx(p)) if x), None)
            if not m:
                return False, ""
            got.append(m.group(0))
        return True, " .. ".join(got)
    if t == "vocab":
        rx = VOCAB_RX.get(attr.get("vocab"), {}).get(v)
        if rx is None:
            return None, ""
        m = re.search(rx, text)
        return m is not None, m.group(0) if m else ""
    return None, ""


def _bad_value(attr, v):
    t = attr.get("type")
    if t == "date" and not _ONE_RE.match(v):
        return "«%s»: a date as YYYY-MM-DD (or YYYY-MM, YYYY when the copy prints no more)" % v
    # K446 (C13, K439x6's audit): the shape alone took «2024-13-12» (then an IndexError in `_date_rx`, exit 1),
    # «2024-02-30» and «2024-11-31» («rests on your word» - and the received-day line read nothing from the banked
    # value) and «2024-00-12» (read as December 12); the value is read as `_one` reads every banked date
    if t == "date" and _one(v) is None:
        return "«%s»: %s - a date as YYYY-MM-DD (or YYYY-MM, YYYY when the copy prints no more)" % (v, NO_DATE)
    # K439o (K439n2 D11): `period` is any span - a figure's, a role's, a display's run - so its words stop naming a
    # figure (ledger E-1648: a borrowed type kept its first criterion's noun); a day-precise range of one year is
    # listed too (find()'s _range_rx reads it as printed)
    if t == "period" and span(v) is None:
        return "«%s»: a span - 2016, 2016-09, 2016-09-14, 2015-2017 or 2022-03-03..2022-04-15" % v
    if t == "vocab" and v not in VOCABS.get(attr.get("vocab"), ()):
        return "«%s»: one of %s" % (v, ", ".join(VOCABS.get(attr.get("vocab"), ())))
    if t == "lang" and not LANG_RE.match(v):
        return "«%s»: a language code, e.g. ru, es, zh" % v
    # K439z3b (K439z3 E1): one of the category's criterion ids (`slots_of` puts them on the attribute) - never the
    # one-time route (F.2: no comparable evidence for the one-time achievement) and never another category's id
    if t == "criterion" and v.strip().lower() not in (attr.get("values") or ()):
        return "«%s»: one of %s - the criterion it stands in for" % (v, ", ".join(attr.get("values") or ()) or
                                                                     "the category's criterion ids")
    if t == "text" and len(v) > (80 if attr.get("noun") else 300):
        return "«%s…»: %d characters at most - a name or a title as printed, never a passage" % (
            v[:40], 80 if attr.get("noun") else 300)
    return None


def _hint(attr, slot=None, anchor=None):
    """The placeholder of a value in a ready command."""
    t = attr.get("type")
    if t == "date":
        return "YYYY-MM-DD"
    # K439o (K439n2 D11): the period's placeholder names any span, not a figure's; a day-precise range is listed too
    if t == "period":
        return "<2016|2016-09|2016-09-14|2015-2017|2022-03-03..2022-04-15>"
    if t == "vocab":
        return "<%s>" % "|".join(VOCABS.get(attr.get("vocab"), ()))
    if t == "criterion":                      # K439z3b (K439z3 E1): the category's criterion ids, from `slots_of`
        return "<%s>" % ("|".join(attr.get("values") or ()) or "criterion id")
    if t == "lang":
        return "<code>"
    if attr.get("noun"):
        if slot is not None and slot["kind"] == "companion":
            return "<as its %s names it>" % anchor["id"]
        return "<the %s's name>" % attr["noun"]
    return "<as printed>"


def optional_sets(slot, anchor):
    """The `--set` keys of a slot that are not needed - printed apart, so the command itself parses (K267's pin)."""
    b = bind_of(slot, anchor)
    return ['--set "%s=%s"' % (at["id"], _hint(at, slot, anchor)) for at in attrs_of(slot, anchor)
            if not at.get("need") and at is not b]


def command(crit_id, slot, anchor, for_id=None, optional=True):
    """The ready `facts add --slot` command of a slot: its needed `--set` keys from its attributes; the optional ones
    after it in parentheses (`optional=False`: the command alone)."""
    bits = ['krokai facts add --exhibit <id> --from "<its first words>" --to "<its last words>" --slot %s/%s'
            % (crit_id, slot["id"])]
    if slot.get("own_side"):            # K439u2-b (K439u2 P3): the record and the own side are one fact
        bits.append("--side own")
    if slot.get("per") == "anchor":
        bits.append("--for %s" % (for_id or "<the F-number of its %s>" % anchor["id"]))
    b = bind_of(slot, anchor)
    bits += ['--set "%s=%s"' % (at["id"], _hint(at, slot, anchor)) for at in attrs_of(slot, anchor)
             if at.get("need") or at is b]
    opt = optional_sets(slot, anchor) + ([own_flags_words()] if slot.get("own_side") else [])
    return " ".join(bits + ["--apply"]) + (" (optional: %s)" % " ".join(opt) if optional and opt else "")


def own_flags_words():
    """K439u2-b (K439u2 P3): the own side's comparison flags beside a salary criterion's anchor command - listed apart,
    by name as `facts add --help` prints them, so the command itself parses (K267)."""
    return "the own side's flags (`krokai facts add --help`): %s" % " ".join("--" + f.replace("_", "-")
                                                                           for f in OWN_FLAGS)


# ============================================================================================ facts add --slot
def _def_key(at):
    """K446 (C14): what makes two slots' attributes of one id read a value the same way - its type, its vocabulary,
    whether it names a body (`_bad_value` allows a noun 80 characters, other text 300)."""
    return at.get("type"), at.get("vocab") or "", bool(at.get("noun"))


def _kinds(rows):
    """K446 (C14): [(slot labels, attribute)] - one entry per different definition of a key among the named slots
    (`rows`: [(«<criterion>/<slot>», attribute)] in --slot order), the first attribute of each kept."""
    out = collections.OrderedDict()
    for label, at in rows:
        out.setdefault(_def_key(at), ([], at))[0].append(label)
    return list(out.values())


def plan(a, cat, bank):
    """`facts add --slot <criterion>/<slot>[,...] --set <attr>=<value> ... [--for F-n]`: (plan, problems). The plan:
    {"slots": [(criterion, slot id)], "values": [(attr id, value)], "for": [fact ids]} - None when anything is wrong."""
    g = lambda k: getattr(a, k, None)                                          # noqa: E731
    out, pairs = [], []
    raw = [p.strip().lower() for p in re.split(r"[,;]", g("slot") or "") if p.strip()]
    # K439u2-b (K439u2 P4): a salary criterion's anchor IS the own side - its fact takes the side's flags; any other
    # slot (that criterion's companions included) still refuses them
    own = own_slot(cat, g("slot"))
    allowed = ("side", "period", "source_kind", "prospective") + SALARY_FLAGS if own else ()
    for k in ("side", "criterion") + tuple(sorted(set(ITEM_FLAGS[1:] + CONTEXT_FLAGS))) + SALARY_FLAGS + ("prospective",):
        if g(k) and k not in allowed:
            out.append("--%s does not go with --slot: each value is a --set <key>=<value> of the slot"
                       % k.replace("_", "-"))
    if not raw:
        out.append("--slot: <criterion>/<slot>, e.g. awards/award (`krokai agents --petition <category> --criterion "
                   "<id>` prints each slot's command)")
    for p in raw:
        c, _, s = p.partition("/")
        crit = _crit(cat, c)
        if crit is None:
            out.append("--slot %s: %s has no criterion «%s» - its criteria: %s" % (p, (cat or {}).get("id"), c, ", ".join(
                i for i, _c in holders(cat))))
            continue
        if crit.get("compares") and not slots_of(cat, c):
            out.append("--slot %s: %s compares two figures - bank each with --side own|benchmark, never a slot" % (p, c))
            continue
        if _own_anchor(cat, p):
            if len(raw) > 1:
                out.append("--slot %s goes alone: the own side's record is one fact of the salary comparison" % p)
                continue
            if g("side") == "benchmark":
                out.append("--slot %s: a benchmark never takes a slot - bank it with --side benchmark and no --slot"
                           % p)
                continue
            if g("side") != "own":
                out.append("--slot %s is the own side's record: give --side own with it (and the side's flags) - the "
                           "record and the side are one fact" % p)
                continue
        sl = slots_of(cat, c)
        slot = next((x for x in sl if x["id"] == s), None)
        if not sl:
            out.append("--slot %s: krokai's data has no slots for %s yet - bank the fact without --slot" % (p, c))
        elif slot is None:
            out.append("--slot %s: %s has no slot «%s» - its slots: %s" % (p, c, s, ", ".join(x["id"] for x in sl)))
        elif (c, s) in [(x[0], x[1]["id"]) for x in pairs]:
            out.append("--slot %s twice" % p)
        else:
            pairs.append((c, slot, anchor_of(sl)))
    if out:
        return None, out
    # K446 (C14, K439x6's audit): a key two named slots declare was checked against the FIRST slot's definition only
    # - `--slot commercial-success/record,commercial-success/part --set kind=film` banked «film» as the part's kind
    # (credits, billing, ...), the reverse order refused it; 23 attribute ids are declared differently inside one
    # category (eb1a `kind` 13 ways, `date` a day or a run). Each value is checked against every definition its slots
    # hold, and a refusal names the slots of the definition that refuses it when there are several
    declared, defs = collections.OrderedDict(), collections.OrderedDict()
    for c, slot, anc in pairs:
        for at in attrs_of(slot, anc):
            declared.setdefault(at["id"], at)
            defs.setdefault(at["id"], []).append(("%s/%s" % (c, slot["id"]), at))
    vals, unknown = {}, []
    for item in g("set") or ():
        k, eq, v = item.partition("=")
        k, v = k.strip().lower(), " ".join(v.split())
        if not eq or not k or not v:
            out.append("--set «%s»: <key>=<value>, e.g. --set \"date=2019-05-02\"" % item)
        elif k in vals:
            out.append("--set %s twice - one value per key" % k)
        elif k not in declared:
            unknown.append(k)
        else:
            kinds = _kinds(defs[k])
            for labels, at in kinds:
                bad = _bad_value(at, v)
                if bad:
                    out.append("--set %s=%s%s" % (k, bad, (" (%s)" % ", ".join(labels)) if len(kinds) > 1 else ""))
            # K439z3b: a criterion id is banked as the data spells it (lower case), as a language code is
            vals[k] = v.lower() if any(at["type"] in ("lang", "criterion") for _l, at in defs[k]) else v
    if unknown:
        out.append("--set %s: not a key of %s - its keys:%s" % (", ".join(unknown), ", ".join(
            "%s/%s" % (c, s["id"]) for c, s, _a in pairs), "".join(
            "\n     %-12s %s%s%s" % (k, at["type"] + (" (%s)" % at["vocab"] if at.get("vocab") else ""),
                                     "   needed" if at.get("need") else "",
                                     ("   - %s" % ", ".join(labels)) if len(kinds) > 1 else "")
            for k, kinds in ((k, _kinds(rows)) for k, rows in defs.items()) for labels, at in kinds)))
    fors = []
    fv = g("for_")                  # K439c2 (K439c M1): --for repeats (argparse «append»); a second flag kept only the
    if isinstance(fv, (list, tuple)):   # last one, silently - each flag may still hold a comma list
        fv = ",".join(x for x in fv if x)
    for x in re.split(r"[,;\s]+", fv or ""):
        if not x:
            continue
        if not re.match(r"^[Ff]-\d{1,4}$", x):
            out.append("--for «%s»: a fact id of the bank, e.g. F-007" % x)
            continue
        fors.append("F-%03d" % int(x[2:]))
    by_fact = [(c, s, anc) for c, s, anc in pairs if s.get("per") == "anchor"]
    if fors and not by_fact:
        # K440c5: a slot bound to nothing (per: matter) is asked once in the matter - its words, not «by name»
        out.append("--for goes with a slot bound by fact (its data says per: anchor) - %s %s" % (
            ", ".join("%s/%s" % (c, s["id"]) for c, s, _a in pairs),
            "binds to nothing (per: matter): it is banked once in the matter, with no --for"
            if all(s.get("per") == MATTER for _c, s, _a in pairs) else "binds by name or is an anchor"))
    for c, s, anc in by_fact:
        if not fors:
            out.append("--slot %s/%s is bound to its %s by fact: --for F-n (the %s's id in the fact bank)"
                       % (c, s["id"], anc["id"], anc["id"]))
        for f in fors:
            if f not in (bank or {}):
                out.append("--for %s: the fact bank holds no %s" % (f, f))
            elif (c, anc["id"]) not in placements(bank[f], cat):
                out.append("--for %s: not a banked %s of %s (%s/%s) - bank the %s first" % (f, anc["id"], c, c,
                                                                                         anc["id"], anc["id"]))
    for c, s, anc in pairs:
        b = bind_of(s, anc)
        if b and not vals.get(b["id"]):
            out.append("--slot %s/%s is one dossier per %s: --set \"%s=%s\" joins it to the %s(s) naming it"
                       % (c, s["id"], b.get("noun") or b["id"], b["id"], _hint(b, s, anc), anc["id"]))
    if out:
        return None, out
    return {"slots": [(c, s["id"]) for c, s, _a in pairs], "values": [(k, vals[k]) for k in declared if k in vals],
            "for": fors, "own": own}, []


def own_slot(cat, value):
    """K439u2-b: True when every slot of a --slot value names a salary criterion's anchor (the own side's record) -
    `facts add` then checks the side's flags (`salary.problems`) and writes the side's lines beside the slot's."""
    raw = [p.strip().lower() for p in re.split(r"[,;]", value or "") if p.strip()]
    return bool(raw) and all(_own_anchor(cat, p) for p in raw)


def _own_anchor(cat, p):
    """K439u2-b: True when `p` («<criterion>/<slot>») names the anchor of a criterion that compares two figures."""
    c, _, s = (p or "").strip().lower().partition("/")
    crit = _crit(cat, c)
    return bool(crit and crit.get("compares") and (anchor_of(slots_of(cat, c)) or {}).get("id") == s)


def plan_lines(p):
    """The bank lines of a --slot fact: Slot (one comma line - read_bank keeps the last of a repeated key, K377 C3),
    Criterion (derived: every reader of «Criterion» keeps working), For, one line per value."""
    crits = []
    for c, _s in p["slots"]:
        if c not in crits:
            crits.append(c)
    out = ["- Slot: %s" % ", ".join("%s/%s" % x for x in p["slots"]), "- Criterion: %s" % ", ".join(crits)]
    if p["for"]:
        out.append("- For: %s" % ", ".join(p["for"]))
    return out + ["- %s: %s" % (line_name(k), v) for k, v in p["values"]]


def plan_said(p, cat, sl):
    """What `facts add --slot` prints: each value and where the slice says it (K377 P5) - or that it does not."""
    vals = dict(p["values"])
    out, seen = [], set()
    for c, sid in p["slots"]:
        sl_ = slots_of(cat, c)
        slot = next(x for x in sl_ if x["id"] == sid)
        anc = anchor_of(sl_)
        out.append("slot    : %s/%s (%s)%s - `krokai petition status %s` sets it in its slot" % (
            c, sid, slot["kind"], (" of %s" % ", ".join(p["for"])) if slot.get("per") == "anchor" else "", c))
        for at in attrs_of(slot, anc):
            # K446 (C14): a key a later slot declares another way is printed again under it - read by its own
            # definition (its vocabulary's words found or not); one definition is printed once, as before
            dk = (at["id"],) + _def_key(at)
            if dk in seen:
                continue
            seen.add(dk)
            v = vals.get(at["id"])
            if not v:
                if at.get("need"):
                    out.append("   %-12s -   🟡 not given - `petition status` names it%s" % (at["id"], (
                        " unless another fact for the same %s holds it" % anc["id"]) if "parts" in slot["checks"]
                        else ""))
                continue
            st, words = find(at, v, sl)
            # K439z3b (K439z3 E1): the criterion a piece of comparable evidence stands in for is a person's statement
            note = ("   found: «%s»" % words if st else "   🟡 the slice does not say it - it rests on your word there"
                    if st is False else "   (a name: how facts join - never tested)" if at.get("noun") else
                    "   (your statement of which criterion it stands in for - never looked for in the slice)"
                    if at.get("type") == "criterion" else "")
            out.append("   %-12s %s%s" % (at["id"], v, note))
    return out


# ============================================================================================ reading an entry
def placements(e, cat):
    """[(criterion, slot id)] one bank entry sits in: its «Slot» line, or an old «Side: item|context» line read through
    the slot whose «legacy» names that side (an item in each criterion its «Criterion» names; a context fact - it named
    no criterion - in every criterion with such a slot)."""
    raw = ((e or {}).get("slot") or "").strip()
    if raw:
        return [tuple(x.strip().lower().split("/", 1)) for x in raw.split(",") if "/" in x]
    side = ((e or {}).get("side") or "").strip().lower()
    if side not in SIDES:
        return []
    crits = criteria_of(e.get("criterion")) if side == "item" else [
        c.get("id") for c in (cat or {}).get("criteria") or () if isinstance(c, dict)]
    return [(c, s["id"]) for c in crits for s in slots_of(cat, c) if (s.get("legacy") or {}).get("side") == side]


def _fact(fid, e, attrs):
    # K439g: «old» - an entry placed through its «Side» line (K376's `--side item|context`), which holds none of the
    # attributes added since; `_look` says how to bank them
    old = "" if (e.get("slot") or "").strip() else (e.get("side") or "").strip().lower()
    d = {"id": fid, "exhibit": e.get("exhibit") or "?", "sha256": e.get("sha256") or "", "slice": e.get("slice") or "",
         "old": old if old in SIDES else "",
         "values": {a["id"]: (e.get(_key(a["id"])) or "").strip() for a in attrs},
         "for": ["F-%03d" % int(x[2:]) for x in re.split(r"[,;\s]+", e.get("for") or "")
                 if re.match(r"^[Ff]-\d{1,4}$", x)]}
    # K439r (K439q2 D2): a role anchor held one «period» until K439r and holds since + until now. Measured on a copy
    # of the K439p sample: with the slot's new keys and no read of the old one, ten banked roles printed «since not
    # banked» and their periods were printed nowhere. A banked «Period: A..B» (or «2014-2016», or one value) with no
    # Since / Until line is read as since A, until B (one value: since only); `report` names each such fact
    ids = {a["id"] for a in attrs}
    was = (e.get("period") or "").strip()
    v = d["values"]
    if was and "period" not in ids and {"since", "until"} <= ids and not v.get("since") and not v.get("until"):
        m = _YEARS_RE.match(was)
        a, b = (m.group(1), m.group(2)) if m else (was.split("..", 1) if ".." in was else (was, ""))
        v["since"], v["until"], d["was"] = a.strip(), b.strip(), was
    return d


# ============================================================================================ the category data
def data_problems(cat):
    """What is wrong with a category's slot data (lines) - read by `petitions.problems` and the selftest sweep."""
    out = []
    v2 = False
    for cid, c in holders(cat):
        if "slots" not in c:
            continue
        raw = c.get("slots")
        if not isinstance(raw, list) or not raw:
            out.append("%s: «slots» is not a list of slots" % cid)
            continue
        norm = []
        for s in raw:
            miss = [k for k in ("id", "label", "pm", "gatherer", "fact", "decides", "question")
                    if not (s or {}).get(k)] if isinstance(s, dict) else ["(not an object)"]
            if isinstance(s, dict) and not s.get("kind") and not s.get("side"):
                miss.append("kind")
            if miss:
                out.append("%s: slot %s lacks %s" % (cid, (s or {}).get("id") if isinstance(s, dict) else "?",
                                                    ", ".join(miss)))
                continue
            v2 = v2 or bool(s.get("kind") or "attrs" in s)
            n = _normal(s)
            if n is None:
                out.append("%s: slot %s kind «%s» is not anchor or companion (K376: side item or context)"
                           % (cid, s["id"], s.get("kind") or s.get("side")))
                continue
            norm.append((s, n))
        ids = [n["id"] for _s, n in norm]
        if len(set(ids)) != len(ids) or any(not ID_RE.match(str(i)) for i in ids):
            out.append("%s: each slot needs its own lower-case id" % cid)
        anchors = [n for _s, n in norm if n["kind"] == "anchor"]
        if len(anchors) != 1:
            out.append("%s: a criterion's slots hold exactly one anchor (the thing it counts)" % cid)
        anc = anchors[0] if anchors else None
        if c.get("compares"):
            # K439u2-b (K439t2 D1, lifted narrowly): a salary criterion holds one anchor - the own side's record, whose
            # fact IS the own side - and companions bound by fact; a companion keyed by name would need a second fact
            # of the side, and a slot attribute named as a side's line would read the side's value as its own (two
            # homes of one value)
            if any(n["kind"] == "companion" and n.get("per") != "anchor" for _s, n in norm):
                out.append("%s compares two figures (salary): its slots hold one anchor - the own side's record - and "
                           "companions bound by fact (per: anchor)" % cid)
            for _s, n in norm:
                for a in n["attrs"]:
                    if _key(a.get("id") or "") in SIDE_KEYS:
                        out.append("%s/%s: attribute «%s» is a salary side's own line - the side keeps it"
                                   % (cid, n["id"], a.get("id")))
        for s, n in norm:
            out += ["%s/%s: %s" % (cid, n["id"], p) for p in _slot_problems(s, n, anc)]
            # K440z7b (K440z6 D5; ledger E-1780): places sets an anchor's text «place» beside the text «where» of an
            # anchor its criterion's `beside` names - accepted only where both exist
            if "places" in n["checks"] and not (n["kind"] == "anchor" and _where_anchor(cat, c) and any(
                    a.get("id") == "place" and a.get("type") == "text" for a in n["attrs"])):
                out.append("%s/%s: check places sets an anchor's text «place» beside the text «where» of an anchor its "
                           "criterion's beside names" % (cid, n["id"]))
        # K440c4 (K440c2 L2): «routes» - the base routes a slot is asked on (`off_route`); the category's own route ids
        # only (its «base» entries that name a «route» - `criteria.routes_of`, not imported here: criteria imports this)
        rids = [it["route"] for it in (cat or {}).get("base") or () if isinstance(it, dict)
                and isinstance(it.get("route"), str) and it["route"]]
        for s, n in norm:
            if "routes" in s and (cid != BASE or not isinstance(s["routes"], list) or not s["routes"]
                                  or any(r not in rids for r in s["routes"])):
                out.append("%s/%s: routes - a list of the category's base routes (%s), on a slot of the base only"
                           % (cid, n["id"], ", ".join(rids) or "it has none"))
        legs = [(n.get("legacy") or {}).get("side") for _s, n in norm if n.get("legacy")]
        if len(set(legs)) != len(legs):
            out.append("%s: two slots read the same old side" % cid)
    if v2 and (cat or {}).get("slot_schema") != 2:
        out.append("slot_schema: a category whose slots say kind / attrs says \"slot_schema\": 2")
    return out


def _slot_problems(s, n, anc):
    out = []
    if s.get("kind") and s.get("side"):
        out.append("kind and side both - side is K376's name of kind")
    if "attrs" in s and not isinstance(s["attrs"], list):
        out.append("attrs: a list of {id, type, vocab?, need?, noun?}")
    at = n["attrs"]
    if len(at) > MAX_ATTRS:
        out.append("%d attributes - %d at most (a fact is one short slice)" % (len(at), MAX_ATTRS))
    seen = set()
    for a in at:
        aid = a.get("id") or ""
        if not ATTR_RE.match(aid) or aid in seen:
            out.append("attribute «%s»: its own id of lower-case letters, digits and dashes" % aid)
        seen.add(aid)
        if _key(aid) in RESERVED:
            out.append("attribute «%s»: the bank writes «%s» itself" % (aid, line_name(aid)))
        if a.get("type") not in TYPES:
            out.append("attribute %s: type «%s» - one of %s" % (aid, a.get("type"), ", ".join(TYPES)))
        if (a.get("type") == "vocab") != bool(a.get("vocab")) or (a.get("vocab") and a["vocab"] not in VOCABS):
            out.append("attribute %s: a vocab type names one of krokai's vocabularies (%s), no other type does"
                       % (aid, ", ".join(VOCABS)))
        if "need" in a and not isinstance(a["need"], bool):
            out.append("attribute %s: need is true or false" % aid)
        if a.get("noun") and (a.get("type") != "text" or len(str(a["noun"])) > 60):
            out.append("attribute %s: a noun names a text attribute (60 characters at most)" % aid)
    # K377 part 2 (P3): the intake kit's criterion documents that show the slot - ids only (the labels live in
    # petitions/_intake-kit.json; `slots` never reads the kit - the questionnaire and the request list do)
    pr = s.get("proof")
    if pr is not None and (not isinstance(pr, list) or not pr or len(pr) > 4 or len(set(map(str, pr))) != len(pr)
                           or not all(isinstance(d, str) and ID_RE.match(d) for d in pr)):
        out.append("proof: a list of up to 4 different ids of the intake kit's documents")
    if isinstance(s.get("needs"), list) and "attrs" in s:
        if sorted(s["needs"]) != sorted(a["id"] for a in at if a.get("need")):
            out.append("needs and attrs disagree - attrs' need is the one home")
    if len([a for a in at if a.get("noun")]) > 1:
        out.append("two nouns - one attribute names the body")
    bad = [k for k in n["checks"] if k not in CHECKS]
    if bad:
        out.append("checks %s - krokai's are %s" % (", ".join(map(str, bad)), ", ".join(CHECKS)))
    ids = {a.get("id"): a for a in at}
    if "covers" in n["checks"] and not ("period" in ids and anc and any(x.get("id") == "date" for x in anc["attrs"])):
        out.append("check covers needs a period attribute here and a date on the anchor")
    # K439x2b (K439x2 E12): any measure vocabulary with slice words - on an anchor the check reads each fact's slice
    if "one-measure" in n["checks"] and not VOCAB_RX.get((ids.get("measure") or {}).get("vocab")):
        out.append("check one-measure needs a measure attribute (a vocabulary with slice words: %s)"
                   % ", ".join(sorted(VOCAB_RX)))
    if "independent" in n["checks"] and (ids.get("relation") or {}).get("vocab") != "relations":
        out.append("check independent needs a relation attribute (vocab relations)")
    # K439e2 (K439d D5 c): a companion bound by fact reads it too - a membership's rules or its judges' record sliced
    # from an officer's letter (AAO MAR312026_01B2203: no bylaws or official documents, only a letter); a companion
    # keyed by name is still refused (nothing there reads it)
    by_fact = n["kind"] == "companion" and n.get("per") == "anchor"
    # K439k (K439j D5): a companion bound by fact dates itself too - a licensee's letter written after the petition was
    # received (sample 08's A-9, silent at a10c491); a companion keyed by name is still refused
    # K439o (K439n2 D7): a period attribute is a date too (an exhibition anchor dated by its run, «2022-03-03..
    # 2022-04-15»); `_after_filing` reads both through `span()`. The by-name refusal line is kept byte-identical -
    # two selftest pins read «reads an anchor's date attribute»
    if "before-filing" in n["checks"] and n["kind"] != "anchor" and not by_fact:
        out.append("check before-filing reads an anchor's date attribute")
    elif "before-filing" in n["checks"] and not any(a.get("type") in ("date", "period") for a in at):
        out.append("check before-filing reads a date attribute of this slot")
    if "letters-only" in n["checks"] and not by_fact:
        out.append("check letters-only reads the facts bound to one anchor - a companion with per: anchor")
    if "compared" in n["checks"] and not (by_fact and (ids.get("against") or {}).get("type") == "text"):
        out.append("check compared reads a text attribute «against» of a companion with per: anchor")
    # K439k (K439j D10): the criterion's own words a letter may repeat (6 USCIS-PM F.2(B)(3): letters that merely
    # reiterate USCIS' definitions) - phrases of the law's wording, so never scanned for STOP_WORDS (they are the words
    # a letter is named for repeating); a fact read as a letter whose slice holds one is named
    # K440z2 (K440z D3): or on an anchor - the second prong's records are its anchor's own facts (a co-founder's letter
    # banked as a record of the person's position holds «well positioned» there, not in a companion)
    ec = s.get("echo")
    if ec is not None and (not (by_fact or n["kind"] == "anchor") or not isinstance(ec, list) or not ec or len(ec) > 6
                           or any(not isinstance(p, str) or not 3 <= len(p.strip()) <= 80 for p in ec)):
        out.append("echo: up to 6 of the criterion's own phrases (3-80 characters each) on an anchor or a companion "
                   "with per: anchor - a letter's slice holding one is named")
    if "rests-on-letter" in n["checks"] and n["kind"] != "anchor" and not by_fact:
        out.append("check rests-on-letter names an anchor's facts or a companion's bound to one (per: anchor)")
    if "parts" in n["checks"] and not by_fact:
        out.append("check parts reads the facts bound to one anchor - a companion with per: anchor")
    if "in-force" in n["checks"] and not (by_fact and (ids.get("period") or {}).get("type") == "period"
                                          and anc and any(a.get("type") == "date" for a in anc["attrs"])):
        out.append("check in-force sets a period attribute here beside the anchor's first date - a companion with "
                   "per: anchor")
    if "same-level" in n["checks"] and not (by_fact and (ids.get("level") or {}).get("type") == "text"
                                            and anc and any(a.get("id") == "level" and a.get("type") == "text"
                                                            for a in anc["attrs"])):
        out.append("check same-level sets a text level here beside the anchor's level - a companion with per: anchor")
    if "fits-medium" in n["checks"] and not (n["kind"] == "companion" and n.get("per") not in (None, "anchor", MATTER)
                                             and (ids.get("measure") or {}).get("vocab") == "measures"
                                             and anc and any(a.get("id") == "medium" and a.get("vocab") ==
                                                             "published-media" for a in anc["attrs"])):
        out.append("check fits-medium sets a measure here (vocab measures) beside the anchor's medium (vocab "
                   "published-media) - a companion keyed by name")
    if "byline" in n["checks"] and not (n["kind"] == "anchor" and (ids.get("author") or {}).get("type") == "text"):
        out.append("check byline sets an anchor's author (a text attribute) beside casefile.json «beneficiary»")
    # K440l2 (K440k D5): a license's holder too - the person or business the document names as holding it
    # K440r2 (K440q D7): a membership's member too - the name the record prints as the member
    # K440u (K440t D5): a recognition's recipient too - the name its record prints as the recipient (a text attribute:
    # EB-1A's award «recipient» is a vocabulary of postures and carries no «listed»)
    if "listed" in n["checks"] and not (n["kind"] == "anchor" and "text" in ((ids.get("author") or {}).get("type"),
                                                                           (ids.get("credit") or {}).get("type"),
                                                                           (ids.get("holder") or {}).get("type"),
                                                                           (ids.get("member") or {}).get("type"),
                                                                           (ids.get("recipient") or {}).get("type"))):
        out.append("check listed sets an anchor's author or credit (a text attribute) beside casefile.json "
                   "«beneficiary», a license's holder, a membership's member or a recognition's recipient")
    # K440r2 (K440q D6): an anchor's slices, or a companion's keyed by name (the association's own pages)
    if "body-words" in n["checks"] and not (n["kind"] == "anchor" or (n["kind"] == "companion"
                                                                      and n.get("per") not in (None, "anchor",
                                                                                               MATTER))):
        out.append("check body-words reads the slices of an anchor, or of a companion keyed by name")
    if "same-text" in n["checks"] and n["kind"] != "anchor":
        out.append("check same-text compares the texts of an anchor's exhibits")
    if "captured" in n["checks"] and not (n["kind"] == "anchor" and any(a.get("vocab") in WEB_VALUES for a in at)
                                          and any(a.get("type") in ("date", "period") for a in at)):
        out.append("check captured reads an anchor's medium or another vocabulary with web values (%s) and its date or "
                   "run" % ", ".join(sorted(WEB_VALUES)))
    if "same-show" in n["checks"] and not (n["kind"] == "anchor" and (ids.get("work") or {}).get("type") == "text"
                                           and any(a.get("noun") and a.get("type") == "text" for a in at)
                                           and any(a.get("type") in ("date", "period") for a in at)):
        out.append("check same-show sets an anchor's venue (its by-name text attribute), its run and its work (a text "
                   "attribute «work») beside the other anchors'")
    # K439r2 (K439q2 D7): the anchor's by-name text attribute, its start (its first date) and its end (a date «until»)
    if "same-role" in n["checks"] and not (n["kind"] == "anchor"
                                           and any(a.get("noun") and a.get("type") == "text" for a in at)
                                           and any(a.get("type") == "date" for a in at)
                                           and (ids.get("until") or {}).get("type") == "date"):
        out.append("check same-role sets an anchor's organization (its by-name text attribute), its start (its first "
                   "date) and its end (a date «until») beside the other anchors'")
    # K439r2 (K439q2 D8): a companion keyed by name - the part of its body its facts speak of beside each anchor's
    if "same-unit" in n["checks"] and not (n["kind"] == "companion" and n.get("per") not in (None, "anchor", MATTER)
                                           and (ids.get("unit") or {}).get("type") == "text"
                                           and anc and any(a.get("id") == "unit" and a.get("type") == "text"
                                                           for a in anc["attrs"])):
        out.append("check same-unit sets the unit this companion's facts speak of (a text attribute «unit») beside "
                   "each anchor's unit - a companion keyed by name")
    # K439x2b (K439x2 E10): a comparison bound by fact - its measure of the anchor's vocabulary, its period and a text
    # territory, as the anchor holds them
    aids = {a.get("id"): a for a in (anc or {}).get("attrs") or ()}
    if "same-measure" in n["checks"] and not (
            by_fact and (ids.get("measure") or {}).get("vocab")
            and (ids.get("measure") or {}).get("vocab") == (aids.get("measure") or {}).get("vocab")
            and all((x.get("period") or {}).get("type") == "period" and (x.get("territory") or {}).get("type") == "text"
                    for x in (ids, aids))):
        out.append("check same-measure sets a measure (the anchor's vocabulary), a period and a text territory here "
                   "beside the anchor's - a companion with per: anchor")
    # K439x2b (K439x2 E11): the work's title and its measure, beside the other anchors'
    if "same-work" in n["checks"] and not (n["kind"] == "anchor" and (ids.get("work") or {}).get("type") == "text"
                                           and (ids.get("measure") or {}).get("type") == "vocab"):
        out.append("check same-work sets an anchor's work (a text attribute «work») and its measure (a vocabulary) "
                   "beside the other anchors'")
    # K440x2 (K440w D2, D4, D5): the first prong's three checks, each on the shape it reads
    if "statements" in n["checks"] and not (n["kind"] == "anchor" and (ids.get("date") or {}).get("type") == "date"
                                            and (ids.get("through") or {}).get("type") == "vocab"):
        out.append("check statements sets an anchor's statements side by side - a date attribute «date» and a "
                   "vocabulary «through»")
    if "gains" in n["checks"] and not (n["kind"] == "companion" and n.get("per") == "anchor"
                                       and (ids.get("gains") or {}).get("vocab") == "impact-gains"):
        out.append("check gains reads a companion with per: anchor and a «gains» attribute (vocab impact-gains)")
    # K440z2 (K440z D3): or an anchor - a business plan offered for the person's position is the second prong's own
    # record; which doc-kind values are the person's own side is the vocabulary's (OWN_DOCS)
    if "own-figures" in n["checks"] and not ((by_fact or n["kind"] == "anchor") and (
            (ids.get("relation") or {}).get("vocab") == "relations" or (ids.get("doc-kind") or {}).get("type") == "vocab")):
        out.append("check own-figures reads an anchor or a companion with per: anchor, with a relation (vocab relations) "
                   "or a doc-kind vocabulary")
    # K440z4 (K440z D3): the second prong's four checks read an anchor's own facts (ledger E-1780: a check is accepted
    # only on the kind of slot the runtime reads it on)
    # K440z7 (K440z6 D13): factors and commitment read any factor vocabulary FACTOR_READ knows (the third prong's
    # waiver-factors too); role stays the second prong's - ROLE_FACTORS are position-factors values
    fvoc = (ids.get("factor") or {}).get("vocab")
    fac, fname = fvoc == "position-factors", " or ".join(sorted(FACTOR_READ))
    if "factors" in n["checks"] and not (n["kind"] == "anchor" and fvoc in FACTOR_READ):
        out.append("check factors reads an anchor with a «factor» attribute (vocab %s)" % fname)
    if "role" in n["checks"] and not (n["kind"] == "anchor" and fac and (ids.get("role") or {}).get("type") == "text"):
        out.append("check role reads an anchor with a «factor» attribute (vocab position-factors) and a text «role»")
    if "commitment" in n["checks"] and not (n["kind"] == "anchor" and fvoc in FACTOR_READ
                                            and (ids.get("commitment") or {}).get("vocab") == "commitments"
                                            and (ids.get("date") or {}).get("type") == "date"):
        out.append("check commitment reads an anchor with a «factor» (vocab %s), a «commitment» (vocab "
                   "commitments) and a date attribute «date»" % fname)
    if "conditions" in n["checks"] and n["kind"] != "anchor":
        out.append("check conditions reads the slices of an anchor")
    # K440z7b (K440z6 D8; ledger E-1780): alone and certification read FACTOR_READ's «alone» / «cert» for the anchor's
    # factor vocabulary - accepted only where the table gives them, and certification only where the «doc-kind»
    # vocabulary holds the record kind it names (places is read in `data_problems`: it needs the criterion's beside)
    fr = FACTOR_READ.get(fvoc) or {}
    if "alone" in n["checks"] and not (n["kind"] == "anchor" and fr.get("alone")):
        out.append("check alone reads an anchor with a «factor» attribute (vocab %s)"
                   % " or ".join(sorted(v for v, r in FACTOR_READ.items() if r.get("alone"))))
    cert = fr.get("cert")
    if "certification" in n["checks"] and not (n["kind"] == "anchor" and cert and cert[1] in VOCABS.get(
            (ids.get("doc-kind") or {}).get("vocab") or "", ())):
        out.append("check certification reads an anchor with a «factor» (vocab %s) and a «doc-kind» whose vocabulary "
                   "holds the record kind it sets beside them" % " or ".join(
                       sorted(v for v, r in FACTOR_READ.items() if r.get("cert"))))
    # K439z3b (K439z3 E1 / E4): a «criterion» attribute's values are computed from the category (`slots_of`), never
    # written in the data; the stands-in check reads one on an anchor
    for a in at:
        if a.get("type") == "criterion" and "values" in a:
            out.append("attribute %s: a criterion type's values are the category's criterion ids - computed, never "
                       "written in the data" % (a.get("id") or ""))
    if "stands-in" in n["checks"] and not (n["kind"] == "anchor" and any(a.get("type") == "criterion" for a in at)):
        out.append("check stands-in sets an anchor's criterion attribute (type criterion) beside that criterion's own "
                   "anchor slot")
    # K440c2 (K440b D2, D3): an evaluation's «joins» (vocab evaluation-joins) beside its degree's length; a job's period
    # beside its degree's conferral date - each a companion bound by fact to that degree
    if "joins" in n["checks"] and not (by_fact and (ids.get("joins") or {}).get("vocab") == "evaluation-joins"
                                       and (ids.get("equates") or {}).get("type") == "text"
                                       and anc and any(a.get("id") == "length" and a.get("type") == "text"
                                                       for a in anc["attrs"])):
        out.append("check joins sets an evaluation's joins (vocab evaluation-joins) and equates (text) beside the "
                   "anchor's length - a companion with per: anchor")
    if "after-degree" in n["checks"] and not (by_fact and (ids.get("period") or {}).get("type") == "period"
                                              and anc and any(a.get("id") == DEGREE_DATES[0] and a.get("type") == "date"
                                                              for a in anc["attrs"])):
        out.append("check after-degree sets a period here beside the anchor's date «%s» (and provisional, if "
                   "declared) - a companion with per: anchor" % DEGREE_DATES[0])
    # K440i (K440h D1): the job lines read the anchor's own facts - a period, and a time basis if declared
    if "jobs" in n["checks"] and not (n["kind"] == "anchor" and (ids.get("period") or {}).get("type") == "period"
                                      and (ids.get("time-basis") or {}).get("vocab", "time-bases") == "time-bases"):
        out.append("check jobs reads the period (and time-basis, vocab time-bases) of an anchor slot")
    # K440c7 (L3): the certificate's date stands for the anchor's provisional date - a companion bound by fact with a
    # date attribute «date», beside an anchor that declares both of a degree's dates
    if "provisional-date" in n["checks"] and not (
            by_fact and (ids.get("date") or {}).get("type") == "date" and anc
            and all(any(a.get("id") == k and a.get("type") == "date" for a in anc["attrs"]) for k in DEGREE_DATES)):
        out.append("check provisional-date reads a date «date» here as the anchor's provisional date (the anchor "
                   "declares the dates «%s» and «%s») - a companion with per: anchor" % DEGREE_DATES)
    # K440f (K440e D1, D4): an anchor's own - read beside the other criteria's anchors (one-document) and beside the
    # other anchors of its slot by its by-name text attribute and a text attribute «name» (same-award)
    if "one-document" in n["checks"] and n["kind"] != "anchor":
        out.append("check one-document sets an anchor beside another criterion's anchor - an anchor slot")
    if "same-award" in n["checks"] and not (n["kind"] == "anchor" and (ids.get("name") or {}).get("type") == "text"
                                            and any(a.get("noun") and a.get("type") == "text" for a in at)):
        out.append("check same-award sets an anchor's institution (its by-name text attribute) and its award (a text "
                   "attribute «name») beside the other anchors'")
    # K440l (K440k D3, ledger E-1648): the lines name the slot's own thing - a slot with no words of its own would
    # borrow the award's
    elif "same-award" in n["checks"] and n["id"] not in SAME_AWARD_WORDS:
        out.append("check same-award has no words for the slot «%s» - its lines name the slot's own thing (words: %s)"
                   % (n["id"], ", ".join(sorted(SAME_AWARD_WORDS))))
    # K440l (K440k D1): «expiry» is the last day of validity as printed - `_expiry_line` reads it as a date only
    if any(a.get("id") == "expiry" and a.get("type") != "date" for a in at):
        out.append("an attribute «expiry» is a date - the last day of validity as the document prints it")
    # K440l2 (K440k D6, D7): an anchor's own - its facts' slices (kind-words), and its facts beside the anchors of the
    # other criteria that carry one-document (two-criteria)
    for c in ("kind-words", "two-criteria"):
        if c in n["checks"] and n["kind"] != "anchor":
            out.append("check %s reads an anchor's facts - an anchor slot" % c)
    # K439i (K439h D2): a companion bound by fact that is not asked for an anchor holding one of these values - the
    # invitation of an act whose own record is the invitation, an appointment or a count. Measured on sample 08 at
    # f2988e0: seven «nothing is banked in «The request to judge»» lines and seven questions, one of them asking for the
    # invitation the anchor itself holds
    # K439m (K439l2 D6): a companion keyed by NAME takes it too - not asked for a name whose every anchor holds one of
    # the values (a venue whose every article is of a kind that does not take the circulation route). Measured on
    # sample 08 at 444711e: seven empty «The publication's audience» lines, a preprint server and a handbook among them
    nf = s.get("not_for")
    if nf is not None:
        avoc = {a.get("id"): a for a in (anc or {}).get("attrs") or () if a.get("type") == "vocab"}
        if n["kind"] != "companion" or not isinstance(nf, dict) or not nf or any(
                k not in avoc or not isinstance(v, list) or not v
                or any(x not in VOCABS.get(avoc[k].get("vocab"), ()) for x in v) for k, v in nf.items()):
            out.append("not_for: {<a vocab attribute of the anchor>: [values of its vocabulary]} on a companion - "
                       "bound by fact, it is not asked for an anchor holding one of them; keyed by name, not for a "
                       "name whose every anchor holds one")
    # K439c6: the intake kit's revision that added an anchor's question - an older questionnaire or request list lacks
    # its block because krokai asked it later (a 🟡 line, `make --update` adds it), never a block a person deleted
    if "since" in s and (n["kind"] != "anchor" or not s.get("question") or isinstance(s["since"], bool)
                         or not isinstance(s["since"], int) or s["since"] < 1):
        out.append("since: the kit revision (a whole number) that added an anchor's question")
    # K440r2 (K440q D13; the gap K440r measured): the kit revision at which a companion's documents joined its
    # category's line - an older request list names the line's block but not them (`request_list.check`'s later_docs).
    # A key of its own: «since» on a companion stays refused (k439c6 - it speaks of an anchor's question)
    if "joined" in s and (n["kind"] != "companion" or not s.get("proof") or isinstance(s["joined"], bool)
                          or not isinstance(s["joined"], int) or s["joined"] < 1):
        out.append("joined: the kit revision (a whole number) at which a companion's documents joined its category's "
                   "line")
    # K440f2: the kit revision that reworded an anchor's question - an older questionnaire keeps the words its client
    # read (`make --update` changes no line it holds), so `questionnaire` names the block (🟡), never the exit code
    if "reworded" in s and (n["kind"] != "anchor" or not s.get("question") or isinstance(s["reworded"], bool)
                            or not isinstance(s["reworded"], int) or s["reworded"] < 1):
        out.append("reworded: the kit revision (a whole number) that reworded an anchor's question")
    if n["kind"] == "anchor":
        if n.get("per"):
            out.append("an anchor binds to nothing - per belongs to a companion")
        if _PLACE_RX.search(s.get("question") or ""):
            out.append("an anchor's question is asked before anything is banked - no {…} in it")
    else:
        per = n.get("per")
        if not per:
            out.append("a companion says per: anchor (bound by fact), per: <an attribute of the anchor> (by name) or "
                       "per: matter (bound to nothing, asked once in the matter)")
        elif per not in ("anchor", MATTER):
            b = next((a for a in (anc or {}).get("attrs") or () if a.get("id") == per), None)
            if not b or b.get("type") != "text":
                out.append("per «%s»: no text attribute of the anchor by that id" % per)
            elif per in ids:
                out.append("per «%s»: the name it binds by is the anchor's - not declared again here" % per)
        if per == MATTER and n["checks"]:    # K440c5: no check of krokai's reads a fact bound to nothing yet
            out.append("checks %s on a companion with per: matter - none of krokai's checks reads a fact bound to "
                       "nothing" % ", ".join(map(str, n["checks"])))
        # K440c5: a question bound to nothing names no anchor's value - there is none to fill it with
        known = {"dates"} | ({a.get("id") for a in (anc or {}).get("attrs") or ()} if per != MATTER else set())
        for ph in _PLACE_RX.findall(s.get("question") or ""):
            if ph not in known:
                out.append("question: {%s} - only {dates} and the anchor's attributes (%s)" % (ph, ", ".join(
                    sorted(known - {"dates"}))))
    leg = (n.get("legacy") or {}).get("side")
    if leg is not None and (leg not in SIDES or {"item": "anchor", "context": "companion"}[leg] != n["kind"]):
        out.append("legacy side «%s» does not read as this %s" % (leg, n["kind"]))
    for w, who in [d for d in s.get("decides") or () if isinstance(d, (list, tuple)) and len(d) == 2] or [("", "")]:
        if who != "the attorney":
            out.append("decides: «%s - %s» - a slot names the attorney's questions only; the tool's part is printed "
                       "from the types" % (w, who))
    if not isinstance(s.get("decides"), list) or any(not isinstance(d, (list, tuple)) or len(d) != 2
                                                      for d in s.get("decides") or ()):
        out.append("decides: a list of [question, «the attorney»] pairs")
    texts = [s.get(k) for k in ("id", "label", "fact", "gatherer", "question")] + [a.get("noun") for a in at] + [
        d[0] for d in s.get("decides") or () if isinstance(d, (list, tuple)) and d]
    for t in texts:
        m = _STOP_RX.search(str(t or "").lower())
        if m:
            out.append("«%s» in «%s…» - the data never characterizes evidence (the attorney's decision)"
                       % (m.group(1), str(t)[:50]))
    return out


# ============================================================================================ the report
def translation_maps(live):
    """({sha256 of a translation file: the original's sha256}, {the original's sha256: [translation paths]}) from the
    evidence manifest's live files (`evidence.fold`'s first value, K374); two empty dicts for none. The CALLER reads
    the manifest (`criteria.py`): `evidence` imports `facts`, which imports this module - the K194 ratchet's cycle."""
    own, of = {}, {}
    for e in (live or {}).values():
        if e.get("event") == "derive" and e.get("kind") == "translation" and e.get("of"):   # «of»: the original's
            own[e.get("sha256")] = e["of"]                                                    # sha256 (evidence.py)
            of.setdefault(e["of"], []).append(e.get("path"))
    return own, of


def _translated(d, maps):
    """K378g (D13): the leaf's words about the translation a fact was sliced from (by the sha256 the fact took), or
    None - `maps` carries the record's live lines and the matter root after `translation_maps`' pair."""
    live, root = (maps[2], maps[3]) if len(maps) > 3 else ({}, "")
    for e in (live or {}).values():
        if (e.get("event") == "derive" and e.get("kind") == "translation" and d.get("sha256")
                and e.get("sha256") == d["sha256"]):
            return T.fact_translation(e, root, live)
    return None


def _unread_day(a, v):
    """K446 (D4): why a banked date or period value reads as no days - None when it reads (other types: None)."""
    t = a.get("type")
    if t == "date" and _one(v) is None:
        return NO_DATE if _ONE_RE.match(v.strip()) else "not a date as YYYY-MM-DD, YYYY-MM or YYYY"
    if t == "period" and span(v) is None:
        return "no span krokai reads (2016, 2016-09, 2016-09-14, 2015-2017, 2022-03-03..2022-04-15)"
    return None


def _look(d, attrs, where, named, maps, need=True, fix=None, skip=()):
    """The named lines of one fact: needed values not banked, values not in the slice, a language with no
    translation recorded. K439e: `need=False` - a part of a «parts» companion, its needed values read per anchor.
    K439g: `fix` - the «<criterion>/<slot>» an old `--side item|context` fact is banked again in (its flags hold none
    of the attributes added since K376: principle 4, an old bank keeps working and is told what it lacks).
    K440c7 (L3): `skip` - attribute ids whose «not in its slice» line the caller prints itself (a degree's provisional
    date beside its certificate's, `_provisional_lines`)."""
    miss = [a["id"] for a in attrs if a.get("need") and not d["values"].get(a["id"])] if need else []
    if miss:
        named.append("%s (%s): no %s banked - bank each from its copy, or record why the copy prints none%s"
                     % (d["id"], where, " / ".join(miss), (" (an old --side %s fact: --slot %s banks every value)"
                                                           % (d["old"], fix)) if d.get("old") and fix else ""))
    for a in attrs:
        v = d["values"].get(a["id"])
        # K446 (D4): a banked date no reader turns into days (an older krokai took «2024-02-30» and «2024-00-12»; a
        # hand edit «2024-13-30» stopped `petition status` and `petition map` with an IndexError) is named for what it
        # is - the received-day line had dropped it silently (C13k)
        why = _unread_day(a, v) if v else None
        if why:
            named.append("%s (%s): the %s «%s» is %s - no line that times it (the received day, a period that covers "
                         "it) can read it; bank the fact again with the date its copy prints" % (d["id"], where, a["id"],
                                                                                                v, why))
        elif v and a["id"] not in skip and find(a, v, d["slice"])[0] is False:
            named.append("%s (%s): the %s «%s» is not in its slice - it rests on your word there"
                         % (d["id"], where, a["id"], v))
    over = _read_over({"attrs": attrs})   # K440z4 / K440z7: a prong's record reads its own nouns (E-1648)
    for a in attrs:                       # K439c2 (K439b D5 a-b): a posture to read before filing, printed as banked
        v = d["values"].get(a["id"])
        w = VOCAB_READ.get(a.get("vocab") or "", {}).get(v or "") if a.get("type") == "vocab" else None
        if w and over:
            w = over.get((a.get("vocab"), v), w)
        if w:
            named.append("%s (%s): %s «%s» - %s" % (d["id"], where, a["id"], v, w))
    own, of = maps[0], maps[1]
    ft = _translated(d, maps)
    if ft:                  # K378g (K378b D13): the leaf's one wording - its original, its certificate, what was stated
        d["translation"] = "sliced from %s" % ft["words"]
        if T.fact_concern(ft):
            named.append("%s (%s): sliced from %s - `krokai evidence` lists the translation (TRANSLATIONS)"
                         % (d["id"], where, ft["words"]))
    lang = next((d["values"].get(a["id"]) for a in attrs if a.get("type") == "lang" and d["values"].get(a["id"])), "")
    lang = lang.lower()
    if lang and lang != "en":
        if d["sha256"] in own or ft:
            pass                                               # sliced from the translation itself: named above
        elif of.get(d["sha256"]):
            # 🔴 K439g2 (K439f D7): «translation recorded: <path>» read the same for a translation a person stated
            # PARTIAL as for a full one (measured on sample 08's C-1 at b14a549) - the register's own words now stand
            # beside each path (`translations.made_cell`: scope stated full / PARTIAL / not stated, the method), and a
            # PARTIAL one is named: the words this fact rests on may be what it leaves out. «Not stated» is words only,
            # as on every surface since K378f
            mine = [e for e in (maps[2] if len(maps) > 2 else {}).values() if e.get("event") == "derive"
                    and e.get("kind") == "translation" and e.get("of") == d["sha256"]]
            d["translation"] = "translation recorded: %s" % ("; ".join("%s (%s)" % (e.get("path"), T.made_cell(e))
                                                                       for e in mine) or ", ".join(of[d["sha256"]]))
            for e in mine:
                if str(e.get("scope") or "").strip() == "partial":
                    named.append("%s (%s): in «%s» - its translation %s: %s - %s asks for «%s»; whether the words "
                                 "this fact rests on stand in it is a person's reading" % (
                                     d["id"], d["exhibit"], lang, e.get("path"), T.made_cell(e), T.RULE_CITE, FULL))
        else:
            named.append("%s (%s): in «%s» - no translation of its file is recorded (krokai evidence derive "
                         "<translation> --from <its file> --kind translation --language %s)"
                         % (d["id"], d["exhibit"], lang, lang))


def report(cfg, cat, crit_id, bank, live=None, filed=None, letters=None, seen=None):
    """The slot report of one criterion: its slots, the facts that hold them, what is named (🟡 lines) and the
    client's questions. `bank` is `facts.read_bank`'s dict (or None); `live` the evidence manifest's live files
    (`evidence.fold`), read by the caller - None reads as «no translation recorded». K439c4: `filed` ({"date",
    "label", "days"}: the petition's received day, `criteria._filed_day`) and `letters` ({exhibit id: kind}: the
    support statements a person registered, `criteria._registered_letters`) - read by the caller, None reads as none;
    an anchor whose checks name «before-filing» / «rests-on-letter» is set beside them. K439g2: `seen`
    (`criteria._slot_seen`: casefile.json «beneficiary» matched against each byline, the anchors' exhibit texts
    compared) - None: the caller read neither, and the byline / same-text leads say nothing."""
    slots = slots_of(cat, crit_id)
    rep = {"criterion": crit_id, "slots": slots, "anchors": [], "companions": {}, "named": [], "questions": [],
           "orphans": [], "pre": [], "stray": [], "searched": [], "unrecorded": []}
    if not slots:
        return rep
    anc = anchor_of(slots)
    if anc is None:
        return rep
    rep["anchor"] = anc
    by_id = {s["id"]: s for s in slots}
    held = {s["id"]: [] for s in slots}
    for fid in sorted(bank or {}):
        e = bank[fid]
        here = [s for c, s in placements(e, cat) if c == crit_id]
        if not here:
            if crit_id in criteria_of(e.get("criterion")):
                rep["pre"].append((fid, e.get("exhibit") or "?"))
            # K439u2-b (K439u2 P2): an own side banked before its record had a slot writes no «Criterion» line and
            # was placed nowhere - the anchor read «nothing banked» beside banked own sides
            elif anc.get("own_side") and (e.get("side") or "").strip().lower() == "own":
                rep["unrecorded"].append((fid, e.get("exhibit") or "?"))
            continue
        for sid in here:
            if sid not in by_id:
                rep["stray"].append((fid, e.get("exhibit") or "?", sid))
            else:
                held[sid].append(_fact(fid, e, attrs_of(by_id[sid], anc)))
    maps = translation_maps(live) + (live or {}, getattr(cfg, "root", "") or "")   # K378g: + the record and the root
    named = rep["named"]
    anchors = rep["anchors"] = held[anc["id"]]
    # K440c7 (L3): per degree, the provisional date the lines read and what holds it (its certificate, else its own
    # attribute) - {} for a criterion with no slot that carries the check provisional-date
    prov = rep["provisional"] = _provisional(crit_id, slots, anc, anchors, held, (seen or {}).get("routes"))
    recs = record_slots(slots)                          # K440l (K440k D2): the issuer's record of each license
    crit = _crit(cat, crit_id) or {}
    offer = (crit.get("guide") or "its guide") if crit.get("offer_line") is True else None    # K440o (K440n D3)
    for d in anchors:
        if d.get("was"):        # K439r (K439q2 D2): an old «period» read as since / until (`_fact`), never dropped
            named.append("%s (%s): banked with the period «%s» before this slot held since and until - read here as "
                         "since %s%s: re-bank it with --set since=<day> --set until=<day> from its copy" % (
                             d["id"], d["exhibit"], d["was"], d["values"]["since"],
                             ", until %s" % d["values"]["until"] if d["values"]["until"] else ", no until"))
        p = prov.get(d["id"])
        _look(d, anc["attrs"], d["exhibit"], named, maps, fix="%s/%s" % (crit_id, anc["id"]),
              skip=("provisional",) if p else ())
        if p:
            _provisional_lines(d, p, anc, named)
        if not _degree_dates(d, anc, filed, named, p):    # K440c3 (K440b D7): a degree's two dates beside the day
            _after_filing(d, anc, filed, named)
        _expiry_line(d, anc, filed, named, crit_id, records=[(r, c) for r in recs for c in held[r["id"]]
                                                             if d["id"] in c["for"]], rec_slots=recs)   # K440l (D1)
        _on_letter(d, anc, letters, named)
        if offer:                                     # K440o (K440n D3): an offer of pay, where the category says so
            _offer_line(d, (bank or {}).get(d["id"]) or {}, offer, named)
        if anc.get("own_side"):                       # K440o2b (K440n D4 a): a share of a company's profit
            _profit_line(d, (bank or {}).get(d["id"]) or {}, named)
        _anchor_record_lines(d, anc, letters, named)  # K440z2 (K440z D3): independent, own-figures, echo on an anchor
    if anc.get("own_side"):                           # K440o3 (K440n D8): two records of one payer's pay, side by side
        _two_records(named, anchors, bank or {})
    if "factors" in anc["checks"]:                    # K440z4 (K440z D3): a factor of the guide with no record
        _factor_lines(named, anc, anchors)
    if "commitment" in anc["checks"]:                 # K440z4 (K440z D3): what each record of support commits to
        _commitment_lines(named, anc, anchors)
    if "alone" in anc["checks"]:                      # K440z7b (K440z6 D8): every record under a shortage of workers
        _alone_line(named, anc, anchors)
    if "certification" in anc["checks"]:              # K440z7b (K440z6 D8): impracticality beside a labor certification
        _certification_line(named, anc, anchors)
    if "places" in anc["checks"]:                     # K440z7b (K440z6 D5): the records' places beside the «where»
        _places_line(named, anc, anchors, cat, crit, bank or {})
    if "jobs" in anc["checks"]:                       # K440i (K440h D1, D2, D6): the ten-years anchor's jobs
        _job_anchor_lines(named, anc, anchors, seen or {})
        _two_questions(named, cat, crit_id, anc["id"], "after-degree", bank or {})   # K440i2 (K440h D4)
    for s in slots:                                   # K440i2 (K440h D4): the base's job read for the ten years too
        if s["kind"] != "anchor" and "after-degree" in s["checks"]:
            _two_questions(named, cat, crit_id, s["id"], "jobs", bank or {})
    _leads(rep, anc, anchors, seen, maps)
    if "kind-words" in anc["checks"]:                 # K440l2 (K440k D6): the slice's words for another kind
        _kind_lines(rep, cat, crit_id, anc, anchors)
    if "body-words" in anc["checks"]:                 # K440r2 (K440q D6): the slice's words for another kind of body
        _body_lines(rep, cat, crit_id, anc, anchors)
    if "two-criteria" in anc["checks"]:               # K440l2 (K440k D7): one document offered for two criteria
        _two_criteria(named, cat, crit_id, anc["id"], "one-document", bank or {})
    if "one-document" in anc["checks"]:               # K440f (K440e D1): one document banked in two criteria's anchors
        _two_criteria(named, cat, crit_id, anc["id"], "two-criteria", bank or {})    # K440l2 (K440k D7): the other side
        _one_document_lines(rep, cat, crit_id, anc, anchors, bank or {})
    _stands_in(rep, cat, anc, anchors, bank)          # K439z3b (K439z3 E4): comparable evidence beside its criterion
    for s in slots:
        if s["kind"] != "companion":
            continue
        facts = held[s["id"]]
        b = bind_of(s, anc)
        rep["companions"][s["id"]] = info = {"slot": s, "bind": b, "groups": [], "orphans": [], "by_anchor": []}
        attrs = attrs_of(s, anc)
        if b:
            _by_name(rep, s, anc, b, facts, attrs, maps, info)
        elif s.get("per") == MATTER:                 # K440c5 (K440b D4): bound to nothing - asked once in the matter
            _by_matter(rep, s, facts, attrs, maps, info, seen)
        else:
            # K439k3: the other companions bound by fact - the letters-only line reads them (`_by_fact`)
            others = [c for t in slots if t["kind"] == "companion" and t["id"] != s["id"] and not bind_of(t, anc)
                      for c in held[t["id"]]]
            _by_fact(rep, s, anc, facts, attrs, maps, info, letters, filed, others, seen)
        if "body-words" in s["checks"]:               # K440r2 (K440q D6): the association's own pages
            _body_lines(rep, cat, crit_id, s, facts)
    for fid, ex in rep["pre"]:
        named.append("%s (%s): banked for %s before its slots existed (no «Slot» line) - re-bank it with %s"
                     % (fid, ex, crit_id, "--slot %s/%s" % (crit_id, anc["id"])))
    for fid, ex in rep["unrecorded"]:
        named.append("%s (%s): an own side banked with no pay record (no «Slot» line) - re-bank it with --side own and "
                     "its flags, --slot %s/%s, to record which document it is, who paid and its date"
                     % (fid, ex, crit_id, anc["id"]))
    for fid, ex, sid in rep["stray"]:
        named.append("%s (%s): its «Slot» %s/%s is not in this category's data - krokai reads nothing of it here"
                     % (fid, ex, crit_id, sid))
    if not anchors and off_route(anc, (seen or {}).get("routes")):
        rep["off_route"] = off_route(anc, (seen or {}).get("routes"))   # K440c4 (L2): not asked - no line, no question
    elif not anchors:
        named.append("nothing is banked in its anchor slot «%s» yet (%s)" % (anc["id"], command(crit_id, anc, anc)))
        rep["questions"].insert(0, anc["question"])
    # K439x2b: a question is asked once - measured on the K439w sample, the comparison's «For The Northern Line: ...»
    # stood three times, once for each of the film's records with no comparison banked
    rep["questions"] = list(dict.fromkeys(rep["questions"]))
    return rep


def received_words(filed):
    """«the day «<draft>» was received» (or «the first of N days ...») for `criteria._filed_day`'s dict - the words
    every received-day line prints (`_after_filing`, K439z4's year listing)."""
    return ("the day «%s» was received" if (filed.get("days") or 1) == 1 else
            "the first of %d days «%%s» was received" % filed["days"]) % filed.get("label")


def _after_filing(d, anc, filed, named, slot=None):
    """K439c4 (K439b D5 e): an anchor dated after the petition's received day, or a date the day falls within - one
    🟡 line, never the exit code; nothing with no received day recorded, no date banked, or a date wholly before.
    K439k (K439j D5): `slot` - a companion bound by fact, dated by its own date attribute: the line names the anchor
    its fact is banked for, and that a later document may record earlier facts (8 C.F.R. § 103.2(b)(1), (b)(12) look
    to the facts at filing; which facts a document dates is not its own day).
    K439o (K439n2 D7): the date attribute is read with `span()` - a `period` ran through here as `None` and skipped the
    check; a range dated «March 3-April 15, 2022» whose first day is before the received day and last day after (the
    received day falls within the run) is a 🟡 line too - the days the record must show are the ones on or before the
    received day. `_one(v) is not None` = one value (yr / yr-mo / yr-mo-d): keep the one-day wording; else a run."""
    s = slot or anc
    if not filed or "before-filing" not in s["checks"]:
        return
    a = next((x for x in s["attrs"] if x.get("type") in ("date", "period")), None)
    if a is None:
        return
    v = d["values"].get(a["id"])
    sp = span(v) if v else None
    day = _one(filed.get("date"))
    if not sp or not day or sp[1] < day[0]:
        return
    the = received_words(filed)
    one_value = _one(v) is not None
    # K440i (K440h D1): the ten-years anchor's jobs (check «jobs») read as the base's job after the degree reads them
    if (slot is not None and "after-degree" in slot["checks"]) or (slot is None and "jobs" in anc["checks"]):
        # K440c3 (K440b D7): a job's period is the work itself, not the day a document was made - measured on main
        # 977037d (K440c3's before arm, the sample's day moved to 2017-01-10): two jobs that began after the received
        # day read «a later document may record earlier facts»
        if sp[0] > day[0]:
            named.append("%s (%s): its period %s starts after %s, %s (casefile.json «filed»; %s) - all of it is work after "
                         "that day: which months count is the attorney's reading"
                         % (d["id"], d["exhibit"], v, filed["date"], the, FILED_AT))
        else:
            named.append("%s (%s): its period %s holds %s, %s (casefile.json «filed»; %s) - the months after that day are "
                         "work after it: which months count is the attorney's reading"
                         % (d["id"], d["exhibit"], v, filed["date"], the, FILED_AT))
        return
    if slot is not None:
        of = ("a record about %s, the %s it is banked for" % (", ".join(d.get("for") or ()), anc["id"])
              if d.get("for") else "a record banked for no %s" % anc["id"])
        if sp[0] > day[0]:
            named.append("%s (%s): dated %s - after %s, %s (casefile.json «filed»; %s) - %s: a later document may "
                         "record earlier facts - which facts it dates, and whether they count, is the attorney's reading"
                         % (d["id"], d["exhibit"], v, filed["date"], the, FILED_AT, of))
        elif one_value:
            named.append("%s (%s): dated %s - %s, %s (casefile.json «filed»), falls within it: which came first is for "
                         "the document to show - %s (%s)" % (d["id"], d["exhibit"], v, filed["date"], the, of, FILED_AT))
        else:
            named.append("%s (%s): dated %s - %s, %s (casefile.json «filed»), falls within this run: the days the "
                         "record must show are the ones on or before %s - %s (%s)" % (
                             d["id"], d["exhibit"], v, filed["date"], the, filed["date"], of, FILED_AT))
        return
    if _pays(anc):
        # K439u2-b (K439t2 D2): a pay record dated after the received day - in the decisions K439t2 re-opened (L6, L7)
        # later pay statements were refused and a later contract credited beside the other evidence: the line asks
        # what the record shows of the pay before that day, never whether it counts (ledger E-1648: its own words)
        if sp[0] > day[0]:
            named.append("%s (%s): dated %s - after %s, %s (casefile.json «filed»; %s) - a pay record dated after that "
                         "day: what it shows of the pay before it is the attorney's reading"
                         % (d["id"], d["exhibit"], v, filed["date"], the, FILED_AT))
        else:
            named.append("%s (%s): dated %s - %s, %s (casefile.json «filed»), falls within it: whether it records pay "
                         "before that day is for the record itself to show (%s)"
                         % (d["id"], d["exhibit"], v, filed["date"], the, FILED_AT))
        return
    noun = "figure" if _figures(anc) else anc["id"]     # K439x2b (E17): never «the record's own record»
    if sp[0] > day[0]:
        named.append("%s (%s): dated %s - after %s, %s (casefile.json «filed»; %s) - whether it counts is the attorney's "
                     "reading" % (d["id"], d["exhibit"], v, filed["date"], the, FILED_AT))
    elif one_value:
        named.append("%s (%s): dated %s - %s, %s (casefile.json «filed»), falls within it: which came first is for the "
                     "%s's own record to show (%s)" % (d["id"], d["exhibit"], v, filed["date"], the, noun, FILED_AT))
    else:
        named.append("%s (%s): dated %s - %s, %s (casefile.json «filed»), falls within this run: the days the %s's own "
                     "record must show are the ones on or before %s (%s)" % (
                         d["id"], d["exhibit"], v, filed["date"], the, noun, filed["date"], FILED_AT))


def record_slots(slots):
    """K440l (K440k D2): the companions bound by fact that hold a record of their anchor's validity - those declaring a
    date attribute «expiry» (eb2-niw's license/record: the issuer's lookup, letter or certificate, a renewal among
    them)."""
    return [s for s in slots if s["kind"] == "companion" and s.get("per") == "anchor"
            and any(a.get("id") == "expiry" and a.get("type") == "date" for a in s["attrs"])]


def _expiry_line(d, anc, filed, named, crit_id=None, slot=None, records=(), rec_slots=()):
    """K440l (K440k D1, D2): an «expiry» - the last day of validity a document prints - wholly before the petition's
    received day (every day the value can mean is before it: «2025-02» ends 2025-02-28): one 🟡 line, never the exit
    code; nothing with no received day recorded, no expiry banked or an expiry on or after that day. 8 C.F.R. §
    103.2(b)(1): eligible at the time of filing and through adjudication; the AAO denied (C) on a license or
    certificate issued after filing (APR012025_03B5203 p.3, SEP112026_01B5203 p.3, re-opened by K440k) and read what
    the issuer's own record showed (JUN082026_01B5203 p.3: only a 2010 notice of «initial eligibility»). Measured on
    main 9a5b882 (K440k's sample m2): a license whose card printed «Expires on May 31, 2025» had no key to bank it and
    read no line under any received day. The anchor's line names the records banked for it (`records`: [(slot, fact)])
    or the record slots' ready commands (`rec_slots`); a record's line (`slot`) names the anchor it is banked for. No
    line for an expiry after the day: whether it held through adjudication is the attorney's reading - krokai reads
    recorded days, never the run's clock (K440k R5)."""
    s = slot or anc
    if not filed or "before-filing" not in s["checks"]:
        return
    if not any(a.get("id") == "expiry" and a.get("type") == "date" for a in s["attrs"]):
        return
    v = d["values"].get("expiry")
    sp = span(v) if v else None
    day = _one(filed.get("date"))
    if not sp or not day or sp[1] >= day[0]:
        return
    head = "%s (%s): its expiry %s is before %s, %s (casefile.json «filed»; %s)" % (
        d["id"], d["exhibit"], v, filed["date"], received_words(filed), FILED_AT)
    if slot is not None:
        of = ("a record about %s, the %s it is banked for" % (", ".join(d.get("for") or ()), anc["id"])
              if d.get("for") else "a record banked for no %s" % anc["id"])
        named.append("%s - %s: the last day of validity it prints is before that day - what it shows of the %s on "
                     "that day is the attorney's reading" % (head, of, anc["id"]))
        return
    if records:
        tail = " - banked for it: %s - read both" % ", ".join(
            "%s (%s%s)" % (c["id"], c["exhibit"], ", expiry %s" % c["values"]["expiry"] if c["values"].get("expiry")
                           else "") for _s, c in records)
    elif rec_slots:
        tail = ": " + "; ".join(command(crit_id, r, anc, for_id=d["id"], optional=False) for r in rec_slots)
    else:
        tail = ""
    named.append("%s - the last day of validity this document prints is before that day: whether the %s was renewed "
                 "by then is for the issuer's record to show%s" % (head, anc["id"], tail))


# K440f (K440e D1): the degree's first date is «date» - the key academic-record's credential reads too, so one
# diploma banked once in both slots carries ONE date (the key was «conferred» from K440c2 to K440f, never released)
DEGREE_DATES = ("date", "provisional")


def _degree_dates(d, anc, filed, named, p=None):
    """K440c7 (L3): `p` - `_provisional`'s entry for this degree: its provisional date is the one its certificate
    prints where one is banked (the line names that fact), else its own attribute, as before.
    K440c3 (K440b D7): a degree's conferral and provisional dates, each beside the petition's received day - for an
    anchor whose date attributes are «date» and «provisional» (eb2-niw's base degree). Measured on main 977037d
    (K440c3's before arm, sample m2 with its day moved to 2017-01-10, then 2016-06-01): a conferral date after the day
    read the generic line, and the provisional date was never set beside the day at all - 6 USCIS-PM F.5 footnote 8
    calls whether every substantive requirement was complete as of a provisional certificate's date a case-specific
    analysis. A conferral date after the day (or one the day falls within) with a provisional date on or before the day:
    ONE line naming the footnote, in place of the generic one; otherwise the generic line for the conferral date, then
    a line of its own for a provisional date after the day or one the day falls within. True when the anchor is a
    degree (the caller then prints nothing more); never whether the degree was complete or counts."""
    ids = {a["id"] for a in anc["attrs"] if a.get("type") == "date"}
    if not all(k in ids for k in DEGREE_DATES):
        return False
    if not filed or "before-filing" not in anc["checks"]:
        return True
    day = _one(filed.get("date"))
    cv = d["values"].get(DEGREE_DATES[0]) or ""
    pv = (p["date"] if p else d["values"].get("provisional")) or ""
    pw = pv + _by_words(p)                              # K440c7: «2016-07-15 (F-015, A-1)» when its certificate holds it
    conf, prov = (_one(cv) if cv else None), (_one(pv) if pv else None)
    if not day:
        return True
    the = received_words(filed)
    if conf and conf[1] >= day[0] and prov and prov[1] <= day[0]:
        head = ("its conferral date %s is after %s, %s" % (cv, filed["date"], the) if conf[0] > day[0] else
                "its conferral date %s - %s, %s, falls within it" % (cv, filed["date"], the))
        named.append("%s (%s): %s (casefile.json «filed»; %s) - and its provisional date %s is on or before that day: 6 "
                     "USCIS-PM F.5 footnote 8: whether every substantive requirement of the degree was complete by the "
                     "provisional date is a case-specific analysis; what the record shows of the degree on that day is "
                     "the attorney's reading" % (d["id"], d["exhibit"], head, FILED_AT, pw))
        return True
    _after_filing(d, anc, filed, named)                 # the conferral date: the line every anchor's first date gets
    if prov and prov[1] >= day[0]:
        if prov[0] > day[0]:
            named.append("%s (%s): its provisional date %s is after %s, %s (casefile.json «filed»; %s) - what the record "
                         "shows of the degree on that day is the attorney's reading"
                         % (d["id"], d["exhibit"], pw, filed["date"], the, FILED_AT))
        else:
            named.append("%s (%s): its provisional date %s - %s, %s (casefile.json «filed»), falls within it: which came "
                         "first is for the certificate to show (%s)" % (d["id"], d["exhibit"], pw, filed["date"], the,
                                                                       FILED_AT))
    return True


def _by_words(p):
    """K440c7 (L3): « (F-015, A-1)» - the certificate a provisional date is read from; empty for the degree's own
    attribute (or no entry)."""
    return " (%s, %s)" % (p["by"]["id"], p["by"]["exhibit"]) if p and p.get("by") else ""


def _provisional(crit_id, slots, anc, anchors, held, routes=None):
    """K440c7 (K440c6 §5, L3): per degree, {"date", "by", "certs", "attr", "early", "slot", "crit", "off"} - the
    provisional date the job and date lines read: the EARLIEST date its own certificates or results notices print where
    one is banked (a companion with the check provisional-date, bound by --for; `by` the fact read), else the degree's
    own «provisional» attribute; `certs` every banked one with a date krokai reads; `early` - a job banked for the
    degree (a companion with the check after-degree) whose period starts before its conferral date; `off` - the
    sections' declared routes when the certificate's slot is not asked on them (`off_route`). {} when no companion of
    the criterion carries the check. 6 USCIS-PM F.5 footnote 8 and Matter of O-A-, Inc., Adopted Decision 2017-03
    look to the date of the provisional certificate; which date that is, and whether it counts, is the attorney's
    reading - krokai reads the earliest only so that every line names the footnote's question."""
    ps = next((s for s in slots if s["kind"] == "companion" and s.get("per") == "anchor"
               and "provisional-date" in s["checks"]), None)
    if ps is None:
        return {}
    jobs = [c for s in slots if s["kind"] == "companion" and "after-degree" in s["checks"] for c in held.get(s["id"]) or ()]
    out = {}
    for i in anchors:
        certs = sorted(((_one(c["values"].get("date") or "")[0], c["values"]["date"], c)
                        for c in held.get(ps["id"]) or () if i["id"] in c["for"] and c["values"].get("date")
                        and _one(c["values"]["date"])), key=lambda x: (x[0], x[2]["id"]))
        attr = i["values"].get("provisional") or ""
        conf = _one(i["values"].get(DEGREE_DATES[0]) or "")
        early = bool(conf) and any(i["id"] in c["for"] and span(c["values"].get("period") or "")
                                   and span(c["values"]["period"])[0] < conf[0] for c in jobs)
        out[i["id"]] = {"date": certs[0][1] if certs else attr, "by": certs[0][2] if certs else None, "certs": certs,
                        "attr": attr, "early": early, "slot": ps, "crit": crit_id, "off": off_route(ps, routes)}
    return out


def _provisional_lines(d, p, anc, named):
    """K440c7 (L3): the degree's own «provisional» attribute beside its certificates (`_provisional`). No certificate
    banked: the attribute's «not in its slice» line, as `_look` prints it, plus the certificate's command (none off
    the slot's routes). Certificates banked: silent when the attribute is empty or equals the date they print; else
    ONE 🟡 line naming every date and what holds it - the lines read the earliest a certificate prints."""
    a = next((x for x in anc["attrs"] if x.get("id") == "provisional"), None)
    attr = p["attr"]
    # `_look`'s own order: a date no reader turns into days gets its «not a date» line there, never this one
    loose = bool(attr) and a is not None and not _unread_day(a, attr) and find(a, attr, d["slice"])[0] is False
    if not p["certs"]:
        if loose:
            named.append("%s (%s): the provisional «%s» is not in its slice - it rests on your word there%s"
                         % (d["id"], d["exhibit"], attr, "" if p["off"] else
                            "; bank the certificate or results notice that prints it: %s"
                            % command(p["crit"], p["slot"], anc, d["id"], optional=False)))
        return
    dates = [v for _k, v, _c in p["certs"]]
    if (not attr or attr in dates) and len(set(dates)) == 1:
        return
    held = (["the degree's own «provisional» %s (%s)" % (attr, "resting on your word there" if loose else "in its slice")]
            if attr and attr not in dates else []) + ["%s (%s) %s" % (c["id"], c["exhibit"], v) for _k, v, c in p["certs"]]
    named.append("%s (%s): its provisional dates differ - %s: the lines here read %s%s, the earliest its certificates "
                 "print; which date the certificate carries, and whether it counts, is the attorney's reading (6 "
                 "USCIS-PM F.5 footnote 8)" % (d["id"], d["exhibit"], ", ".join(held), p["date"], _by_words(p)))


def _pays(anc):
    """K439u2-b: the pay record's shape - an anchor with a «payer» attribute; its lines speak of pay (ledger E-1648)."""
    return any(a.get("id") == "payer" for a in (anc or {}).get("attrs") or ())


def _offer_line(d, e, guide, named):
    """K440o (K440n D3): an own pay record banked --prospective, or of kind offer, named once - only where the
    criterion's data says «offer_line» (EB-2 NIW's (D)). (D) reads «has commanded»; EB-1A's guide (6 USCIS-PM
    F.2(B)(1)) says a credible contract or job offer may show the person has been able to command the pay and O-1's
    rule reads «will command», while F.5 as read on 2026-12-27 (current as of December 18, 2026) prints no sentence
    on an offer, and the AAO would not consider employment or salary that began after filing (APR102025_03B5203). The
    line points at the reader's own copy of the guide rather than saying what it prints: a guide changes, a pointer
    does not. In a salary comparison an offer stays unnamed (salary.py's docstring)."""
    why = [w for w, on in (("banked as prospective (--prospective)",
                            (e.get("prospective") or "").strip().lower() == "yes"),
                           ("a record of kind offer", d["values"].get("kind") == "offer")) if on]
    if why:
        named.append("%s (%s): %s - pay for later work, where this criterion's words speak of pay the person has "
                     "commanded: whether your copy of this category's guide (%s) speaks of an offer of pay, as EB-1A's "
                     "guide (6 USCIS-PM F.2(B)(1)) and O-1's rule (8 C.F.R. § 214.2(o)(3)(iii)(B)(8)) do, and how an "
                     "offer reads here are the attorney's reading" % (d["id"], d["exhibit"], ", ".join(why), guide))


def _profit_line(d, e, named):
    """K440o2b (K440n D4 a): an own side whose pay parts include «profit» (a company's profit, dividend or
    distribution) named once. Every category that holds the pay record reads pay «for services» (8 C.F.R. §
    204.5(h)(3)(ix), (k)(3)(ii)(D); O-1's «remuneration for services»); the IRS reads a distribution apart from wages
    for services («reasonable compensation ... in return for services ... before non-wage distributions», its S
    corporation compensation page, read 2026-12-27); the AAO set a total holding a «[s]hare of annual profits» beside
    salary surveys (MAR052025_01B2203). The line names the part, never whether it counts. The pay parts are read by
    `salary._parts`, the reader `facts add --pay` and the salary comparison use (salary imports no slots: no cycle)."""
    from .salary import _parts
    if "profit" in _parts(e.get("pay")):
        named.append("%s (%s): a pay part «profit» - a company's profit, dividend or distribution, where this "
                     "criterion's words speak of pay for services: what the record shows was paid to the person for "
                     "services, and what it shows as a share of the company's profit, are the attorney's reading"
                     % (d["id"], d["exhibit"]))


def _two_records(named, anchors, bank):
    """K440o3 (K440n D8, as its measurement amended it): two own pay records of one payer (as banked, folded: case,
    spaces, and the points and commas of «Inc.» / «, Inc.»), for periods that overlap (`salary.period_of`: months, or
    years where a fiscal year's months are unknown), that do not plainly agree, named once - each with its figures as
    its slice prints them, its unit, pay parts, period and currency. Plainly agree: one unit, the same pay parts, basis
    and currency, and a figure both slices print. The AAO's records, read 2026-12-27: a CPA's «monthly salary
    equivalent to R$ 30.000,00» for 2019-2021 beside the income tax statements' yearly «Total Taxable Income»
    (24,000.00 in 2019) - «The Petitioner must resolve this inconsistency in the record with independent, objective
    evidence pointing to where the truth lies. Matter of Ho, 19 I&N Dec. 582, 591-92 (BIA 1988)» (AUG142024_07B5203,
    the (D) criterion); an accountant's R$ 860.718,00 for 2016 beside a tax document's income of R$ 850.250,00 in 2016
    (APR042023_01B5203, (D)); stated yearly salaries beside the same year's Forms W-2 - «Although we acknowledge that
    certain discrepancies between IRS Forms W-2 and asserted salaries could be possible» (FEB072020_02B4203). K440n D8
    asked for one unit and the same pay parts: its own case differs in both (a month beside a year, a salary beside a
    total), so the line prints them instead. Measured before the build: 13 sample banks, 58 own sides, no two of one
    payer for an overlapping period. A figure krokai does not read («R$ 30.000,00») agrees with nothing, and the line
    says so. Never whether a record is right."""
    from . import salary
    rows = []
    for d in anchors:
        e = bank.get(d["id"]) or {}
        sd = salary.side_of(e)
        payer = (d["values"].get("payer") or "").strip()
        key = " ".join(re.sub(r"[.,]", " ", salary._fold(payer)).split())
        per = salary.period_of(sd["period"]) if sd else None
        if sd and sd["side"] == "own" and key and per:
            rows.append((d, sd, key, payer, per, salary.amounts(e.get("slice"))))
    for i, (a, sa, ka, pa, qa, ma) in enumerate(rows):
        for b, sb, kb, _pb, qb, mb in rows[i + 1:]:
            both = qa[2] is not None and qb[2] is not None
            if ka != kb or not ((qa[2] & qb[2]) if both else (qa[1] & qb[1])):
                continue
            if all(sa[k] == sb[k] for k in ("unit", "pay", "basis", "currency")) and any(
                    abs(x - y) < 0.005 for _s, x in ma for _t, y in mb):
                continue
            named.append("%s (%s) and %s (%s): two records of pay from «%s» for an overlapping period that do not "
                         "plainly agree - %s; %s: whether the two records agree, and which one the figure rests on, is "
                         "the attorney's reading" % (a["id"], a["exhibit"], b["id"], b["exhibit"], pa,
                                                     _record_words(a, sa, ma), _record_words(b, sb, mb)))


def _record_words(d, sd, am):
    """One record of `_two_records`' line: its kind, its figures as the slice prints them, unit, pay, period."""
    return "%s %s: %s (unit %s, pay %s, period %s%s)" % (
        d["id"], d["values"].get("kind") or "record", ", ".join(s for s, _v in am) or "no figure krokai reads in its "
        "slice", sd["unit"] or "not stated", sd["pay"] or "not stated", sd["period"],
        ", %s" % sd["currency"] if sd["currency"] else "")


def _on_letter(d, anc, letters, named):
    """K439c4 (K439b D5 f): an anchor fact sliced from a support statement a person registered in the letters register
    - the thing counted rests on its writer's word (AAO DEC102025_03B2203, re-opened by K439b: producers' letters
    recognizing the petitioner's participation did not show the award was received; 6 USCIS-PM F.2 n.21 looks to the
    awarding organization's own announcement). A candidate the register does not hold keeps its «no register line»
    note; an excluded entry is never passed in."""
    kind = (letters or {}).get(d["exhibit"]) if "rests-on-letter" in anc["checks"] else None
    if kind and _figures(anc):
        # K439x2b (K439x2 E17, ledger E-1648): the record of a work's figure - «the record's own document» misread
        named.append("%s (%s): sliced from %s, a support statement in the letters register (kind %s) - this figure rests "
                     "on its writer's word; whether the record holds a report of the figure from someone else (a "
                     "tracker, a chart, a certifier) is the attorney's reading" % (d["id"], d["exhibit"], d["exhibit"],
                                                                                   kind))
    elif kind and _stands(anc):
        # K439z3b (K439z3 E5, ledger E-1648): comparable evidence in its own words - the generic line would print
        # «whether the record holds the substitute's own document»; F.2 finds general claims that USCIS should accept
        # witness letters as comparable evidence not persuasive (M.4 prints no such sentence: the page says which)
        named.append("%s (%s): sliced from %s, a support statement in the letters register (kind %s) - the evidence "
                     "offered in place of %s rests on its writer's word; whether a letter is offered as the comparable "
                     "evidence itself is the attorney's reading (%s)" % (
                         d["id"], d["exhibit"], d["exhibit"], kind,
                         d["values"].get(_stands(anc)["id"]) or "a criterion not banked yet", anc.get("pm") or ""))
    elif kind and _positions(anc):
        # K440z3 (K440z2 record §5.2, ledger E-1648): a record of the person's position - the generic line would print
        # «this position rests on its writer's word; whether the record holds the position's own document»
        named.append("%s (%s): sliced from %s, a support statement in the letters register (kind %s) - what it says of "
                     "the person rests on its writer's word; what the records it speaks of show is the attorney's "
                     "reading" % (d["id"], d["exhibit"], d["exhibit"], kind))
    elif kind and _factor_vocab(anc) == "waiver-factors":
        # K440z7 (ledger E-1648): a record offered on the waiver - the generic line would print «this waiver rests on
        # its writer's word; whether the record holds the waiver's own document»
        named.append("%s (%s): sliced from %s, a support statement in the letters register (kind %s) - what it says "
                     "rests on its writer's word; what the records it speaks of show is the attorney's reading"
                     % (d["id"], d["exhibit"], d["exhibit"], kind))
    elif kind:
        named.append("%s (%s): sliced from %s, a support statement in the letters register (kind %s) - this %s rests on "
                     "its writer's word; whether the record holds the %s's own document is the attorney's reading"
                     % (d["id"], d["exhibit"], d["exhibit"], kind, anc["id"], anc["id"]))


def _positions(s):
    """K440z3: an anchor of the second prong of Matter of Dhanasar - one that declares a «position-factors» attribute
    (the vocabulary's presence carries the place, as `_gives` reads its own)."""
    return any(a.get("vocab") == "position-factors" for a in (s or {}).get("attrs") or ())


def _factor_vocab(s):
    """K440z7 (K440z6 D13): the vocabulary of an anchor's «factor» attribute when FACTOR_READ knows it (the second
    prong's position-factors, the third's waiver-factors) - else None."""
    a = next((x for x in (s or {}).get("attrs") or () if isinstance(x, dict) and x.get("id") == "factor"), None)
    return (a or {}).get("vocab") if (a or {}).get("vocab") in FACTOR_READ else None


def _read_over(s):
    """K440z7: the per-value line words a prong's record reads in place of VOCAB_READ's (POSITION_READ, WAIVER_READ),
    by the vocabulary of its «factor» attribute; {} for any other slot."""
    return FACTOR_READ[_factor_vocab(s)]["read"] if _factor_vocab(s) else {}


def _gives(s):
    """K440u (K440t D1): a companion about the giver of a recognition - one that declares a «giver-kinds» attribute;
    its relation line speaks of the giver's tie to the person, never of a measure (ledger E-1648). The vocabulary's
    presence carries the place, as `_figures` and `_stands` read theirs: no line branches on a slot id."""
    return any(a.get("vocab") == "giver-kinds" for a in (s or {}).get("attrs") or ())


def _figures(anc):
    """K439x2b (K439x2 E17): the record of a work's figure - an anchor with a «figure-for» attribute; its lines speak of
    the figure, never «the record's own record» (ledger E-1648)."""
    return any(a.get("id") == "figure-for" for a in (anc or {}).get("attrs") or ())


def _stands(anc):
    """K439z3b (K439z3 E1): the «criterion» attribute of an anchor of comparable evidence (the criterion it stands in
    for), or None - its lines speak of the evidence offered in place of that criterion (ledger E-1648)."""
    return next((a for a in (anc or {}).get("attrs") or () if a.get("type") == "criterion"), None)


def _stands_in(rep, cat, anc, anchors, bank):
    """K439z3b (K439z3 E4, K439z D5): each piece of comparable evidence beside the criterion it stands in for. A banked
    value that is no criterion of the category (a hand edit - `facts add` refuses it) is named with the ids; when that
    criterion's own anchor slot holds banked facts, one 🟡 lead per piece - the guides ask first whether the criterion
    readily applies to the occupation, so a draft that argues it with its own evidence AND offers comparable evidence
    for it reads both. Several pieces for one criterion read no line. Never a verdict, never the exit code."""
    at = _stands(anc)
    if at is None or "stands-in" not in anc["checks"] or not anchors:
        return
    named, ids, own = rep["named"], at.get("values") or criterion_ids(cat), {}
    for d in anchors:
        v = (d["values"].get(at["id"]) or "").strip().lower()
        if not v:
            continue                                   # `_look` names a needed value not banked
        if v not in ids:
            named.append("%s (%s): its %s «%s» is no criterion of %s (%s) - krokai sets it beside no criterion; bank the "
                         "fact again with --set \"%s=<id>\"" % (d["id"], d["exhibit"], at["id"], v,
                                                               (cat or {}).get("id"), ", ".join(ids), at["id"]))
            continue
        if v not in own:
            oa = anchor_of(slots_of(cat, v))
            own[v] = (oa, sorted(f for f, e in (bank or {}).items()
                                 if oa is not None and (v, oa["id"]) in placements(e, cat)))
        oa, fs = own[v]
        if fs:
            named.append("%s (%s) is offered in place of %s, and that criterion's own slot «%s» holds %s too - whether "
                         "%s readily applies to the occupation is the attorney's reading; read both (%s)" % (
                             d["id"], d["exhibit"], v, oa["id"], ", ".join(fs), v, anc.get("pm") or ""))
    rep["searched"].append("the criterion each of %d piece(s) of comparable evidence stands in for, beside that "
                           "criterion's own anchor slot" % len(anchors))


def offered(cat, bank):
    """K439z3b (K439z3 E6, K439z D6): {criterion id: [fact ids]} of the banked comparable evidence - the facts of the
    «comparable» anchor slot by the criterion each stands in for («» when none of the category's ids is banked), for
    the count line's tail (`criteria._threshold`); {} when the category has no such slot or nothing is banked."""
    anc = anchor_of(slots_of(cat, COMPARABLE))
    at = _stands(anc)
    if at is None:
        return {}
    ids, out = at.get("values") or (), collections.OrderedDict()
    for fid in sorted(bank or {}):
        e = bank[fid]
        if (COMPARABLE, anc["id"]) in placements(e, cat):
            v = (e.get(_key(at["id"])) or "").strip().lower()
            out.setdefault(v if v in ids else "", []).append(fid)
    return out


def _capture_of(sha, live, hops=4):
    """K439g2 (K439f D6 c): the `krokai capture` line a fact's file came from - its own (origin capture), or its
    original's through derive lines (the capture's filing copy, an excerpt of it); None when neither is."""
    by_sha = {e.get("sha256"): e for e in (live or {}).values() if e.get("sha256")}
    e = by_sha.get(sha) if sha else None
    for _ in range(hops):
        if e is None:
            return None
        if e.get("origin") == "capture":
            return e
        e = by_sha.get(e.get("of")) if e.get("event") == "derive" and e.get("of") else None
    return None


LISTED_LINK = ("a name-link record ties a printed name to the person (the request list names it: `krokai requests "
               "make`)")


def _listed_lines(rep, anchors, lst, anc=None):
    """K439m2 (K439l2 D8): the «listed» lines - each anchor's banked author beside casefile.json «beneficiary»
    (`criteria._listed_how` matched them). Silent on a whole match; a 🟡 line, never a verdict, for a word matched only
    as its initial, another script, no word of the name, or no author banked - each naming the request list's name-link
    record. What was searched goes to rep["searched"]."""
    named, bene, how = rep["named"], lst.get("bene") or [], lst.get("how") or {}
    if not anchors:
        return
    if lst.get("attr") == "holder":                     # K440l2 (K440k D5): a license's holder, in its own words
        _holder_lines(rep, anchors, bene, how)
        return
    if lst.get("attr") == "member":                     # K440r2 (K440q D7): a membership's member, in its own words
        _member_lines(rep, anchors, bene, how)
        return
    if lst.get("attr") == "recipient":                  # K440u (K440t D5): a recognition's recipient, in its own words
        _recipient_lines(rep, anchors, bene, how)
        return
    if lst.get("attr") == "credit":
        # K439r2 (ledger E-1648): a display's credit stands beside a work - its lines speak of the work shown; an
        # anchor with no «work» (a role) gets lines in its own words. K439r measured the display's words («the name
        # printed beside the work», «a studio, co-creators») on ten roles of a copy of sample 08
        if anc is None or any(a.get("id") == "work" for a in anc["attrs"]):
            _credit_lines(rep, anchors, bene, how)
        else:
            _named_lines(rep, anc, anchors, bene, how)
        return
    if not bene:
        rep["searched"].append("the authors of %d item(s) were set beside no name: casefile.json «beneficiary» is "
                               "empty" % len(anchors))
        return
    rep["searched"].append("the authors of %d item(s) for casefile.json «beneficiary» (%s; a whole match is silent - a "
                           "word matched only as its initial, another script, no word of the name or no author banked "
                           "is named)" % (len(anchors), ", ".join("«%s»" % b for b in bene)))
    for d in anchors:
        k, b, mine, theirs = how.get(d["id"]) or ("whole", "", (), ())
        au = d["values"].get("author") or ""
        if k == "initial":
            named.append("%s (%s): its author «%s» matches casefile.json «beneficiary» «%s» only by an initial - whether "
                         "the name printed is the person's is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], au, b, LISTED_LINK))
        elif k == "script":
            named.append("%s (%s): its author «%s» stands in another script (%s) than casefile.json «beneficiary» (%s: "
                         "%s) - krokai compares no name across scripts; whether the name printed is the person's is "
                         "the attorney's reading; %s" % (
                             d["id"], d["exhibit"], au, " / ".join(s.lower() for s in mine),
                             " / ".join(s.lower() for s in theirs), ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "none":
            named.append("%s (%s): its author «%s» holds no word of casefile.json «beneficiary» (%s) - whether the "
                         "person is among the article's authors is the attorney's reading: read the author list in its "
                         "slice; %s" % (d["id"], d["exhibit"], au, ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "empty":
            named.append("%s (%s): no author banked - the name printed among its authors is not set beside "
                         "casefile.json «beneficiary» (`--set \"author=<as printed>\"`); %s" % (
                             d["id"], d["exhibit"], LISTED_LINK))


# K439o2 (K439n2 D8): the words of a display's printed credit - the guide's first step-one question (6 USCIS-PM
# F.2(B)(1): whether the work displayed is the person's work product), never M.4's listed-author one
_OWN_WORK = ("whether the work shown is the person's own work product is the attorney's reading (6 USCIS-PM F.2(B)(1), "
             "the first question at step one)")


def _credit_lines(rep, anchors, bene, how):
    """K439o2 (K439n2 D8): the «listed» lines of a display's credit (`criteria._credit_how` matched them) - silent when
    the credit names casefile.json «beneficiary» whole and alone; a 🟡 line, never a verdict, for a credit that names
    the person beside other names (a list outside brackets), by an initial only, in another script, not at all (a
    company's or a studio's name), or no credit banked."""
    named = rep["named"]
    if not bene:
        rep["searched"].append("the credits of %d item(s) were set beside no name: casefile.json «beneficiary» is "
                               "empty" % len(anchors))
        return
    rep["searched"].append("the credits of %d item(s) for casefile.json «beneficiary» (%s; a credit naming the person "
                           "whole and alone is silent - beside other names, by an initial only, in another script, not "
                           "at all or not banked is named)" % (len(anchors), ", ".join("«%s»" % b for b in bene)))
    for d in anchors:
        k, b, mine, theirs = how.get(d["id"]) or ("whole", "", (), ())
        cr = d["values"].get("credit") or ""
        if k == "list":
            named.append("%s (%s): its credit «%s» names casefile.json «beneficiary» «%s» beside other names (a team, "
                         "a studio, co-creators) - %s; another record of the display may state the person's part "
                         "(`--set part=...`)" % (d["id"], d["exhibit"], cr, b, _OWN_WORK))
        elif k == "initial":
            named.append("%s (%s): its credit «%s» matches casefile.json «beneficiary» «%s» only by an initial - whether "
                         "the name printed is the person's is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], cr, b, LISTED_LINK))
        elif k == "script":
            named.append("%s (%s): its credit «%s» stands in another script (%s) than casefile.json «beneficiary» (%s: "
                         "%s) - krokai compares no name across scripts; whether the name printed is the person's is "
                         "the attorney's reading; %s" % (
                             d["id"], d["exhibit"], cr, " / ".join(s.lower() for s in mine),
                             " / ".join(s.lower() for s in theirs), ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "none":
            named.append("%s (%s): its credit «%s» does not name casefile.json «beneficiary» (%s) whole or by its "
                         "initials - a company, a studio or a team may be credited in the person's place; %s: read the "
                         "credit in its slice; %s" % (d["id"], d["exhibit"], cr, ", ".join("«%s»" % x for x in bene),
                                                      _OWN_WORK, LISTED_LINK))
        elif k == "empty":
            named.append("%s (%s): no credit banked - the name printed beside the work is not set beside casefile.json "
                         "«beneficiary» (`--set \"credit=<as printed>\"`; a display that prints no name beside the work "
                         "is the attorney's reading); %s" % (d["id"], d["exhibit"], LISTED_LINK))


def _named_lines(rep, anc, anchors, bene, how):
    """K439r2 (K439q2 D1): the «listed» lines of an anchor whose record prints the person's name with no work beside
    it (a role: its letter, its appointment, its chart) - `_credit_lines`' matches in the anchor's own words (ledger
    E-1648): silent when the name printed is casefile.json «beneficiary» whole and alone; a 🟡 line, never a verdict,
    beside other names, by an initial only, in another script, not at all, or not banked."""
    named, noun = rep["named"], anc["id"]
    # K439u2-b (K439t2 D4, ledger E-1648): a pay record's credit is the name it PAYS - an LLC or a corporation can stand
    # in the person's place (K439t2 L4); the role's words («whose role the record names») would misname it
    paid = _pays(anc)
    what = ("the names %d pay record(s) pay" % len(anchors) if paid else
            "the names printed in the records of %d %s(s)" % (len(anchors), noun))
    if not bene:
        rep["searched"].append("%s were set beside no name: casefile.json «beneficiary» is empty" % what)
        return
    rep["searched"].append("%s for casefile.json «beneficiary» (%s; a name that is the person's whole and alone is "
                           "silent - beside other names, by an initial only, in another script, not at all or not "
                           "banked is named)" % (what, ", ".join("«%s»" % b for b in bene)))
    for d in anchors:
        k, b, mine, theirs = how.get(d["id"]) or ("whole", "", (), ())
        cr = d["values"].get("credit") or ""
        if paid and k in ("list", "none", "empty"):
            named.append({
                "list": "%s (%s): the name the record pays «%s» holds casefile.json «beneficiary» «%s» beside other "
                        "names - whom the record pays, and the person's share of it, is the attorney's reading: read "
                        "the record in its slice" % (d["id"], d["exhibit"], cr, b),
                "none": "%s (%s): the name the record pays «%s» does not name casefile.json «beneficiary» (%s) whole or "
                        "by its initials - a record paying a company (an LLC, a corporation) or another person: whom "
                        "it pays is the attorney's reading - read the name in its slice; %s" % (
                            d["id"], d["exhibit"], cr, ", ".join("«%s»" % x for x in bene), LISTED_LINK),
                "empty": "%s (%s): no credit banked - the name the pay record pays is not set beside casefile.json "
                         "«beneficiary» (`--set \"credit=<as printed>\"`); %s" % (d["id"], d["exhibit"], LISTED_LINK)}[k])
        elif k == "list":
            named.append("%s (%s): the name printed «%s» holds casefile.json «beneficiary» «%s» beside other names (a "
                         "%s held with others, a team, a board) - whose %s the record names, and the person's part in "
                         "it, is the attorney's reading: read the record in its slice" % (
                             d["id"], d["exhibit"], cr, b, noun, noun))
        elif k == "initial":
            named.append("%s (%s): the name printed «%s» matches casefile.json «beneficiary» «%s» only by an initial - "
                         "whether the name printed is the person's is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], cr, b, LISTED_LINK))
        elif k == "script":
            named.append("%s (%s): the name printed «%s» stands in another script (%s) than casefile.json «beneficiary» "
                         "(%s: %s) - krokai compares no name across scripts; whether the name printed is the person's "
                         "is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], cr, " / ".join(s.lower() for s in mine),
                             " / ".join(s.lower() for s in theirs), ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "none":
            named.append("%s (%s): the name printed «%s» does not name casefile.json «beneficiary» (%s) whole or by its "
                         "initials - whether the %s its record names is the person's is the attorney's reading: read "
                         "the name in its slice; %s" % (d["id"], d["exhibit"], cr,
                                                        ", ".join("«%s»" % x for x in bene), noun, LISTED_LINK))
        elif k == "empty":
            named.append("%s (%s): no credit banked - the person's name as the %s's record prints it is not set beside "
                         "casefile.json «beneficiary» (`--set \"credit=<as printed>\"`; a record that names the %s and "
                         "no person is the attorney's reading); %s" % (d["id"], d["exhibit"], noun, noun, LISTED_LINK))


def _holder_lines(rep, anchors, bene, how):
    """K440l2 (K440k D5): the «listed» lines of a license's holder - the person or business the document names as
    holding it, as banked (`criteria._holder_how` matched it) - in the license's own words (ledger E-1648). Silent when
    the holder is casefile.json «beneficiary» whole and alone; a 🟡 line, never a verdict, for a holder that names the
    person beside other words (a business named after the person, a firm and its owner, a title), by an initial only, in
    another script, or not at all (a business, another person). The AAO reads (C) on the person's own license
    (MAR112025_03B5203 p.4) and a license to operate a business apart from a license to practice a profession
    (AUG172026_02B5203 p.3); K440k's sample m2 names its person as «owner» inside C-6's slice, so only the holder tells
    the business apart. Licenses with no holder banked share ONE line: the attribute is new to the slot, and every
    license banked before it lacks one - seven lines on that sample, which pushed the overview's other lines out of
    its six."""
    named = rep["named"]
    if not bene:
        rep["searched"].append("the holders of %d license(s) were set beside no name: casefile.json «beneficiary» is "
                               "empty" % len(anchors))
        return
    rep["searched"].append("the holders of %d license(s) for casefile.json «beneficiary» (%s; a holder that is the "
                           "person's name whole and alone is silent - beside other words, by an initial only, in another "
                           "script, not at all or not banked is named)" % (len(anchors), ", ".join("«%s»" % b
                                                                                                  for b in bene)))
    empty = []
    for d in anchors:
        k, b, mine, theirs = how.get(d["id"]) or ("whole", "", (), ())
        ho = d["values"].get("holder") or ""
        if k == "with":
            named.append("%s (%s): its holder «%s» names casefile.json «beneficiary» «%s» beside other words - a "
                         "business named after the person, a firm and its owner, or the person with a title: whose "
                         "license it is, is the attorney's reading - read the holder in its slice" % (
                             d["id"], d["exhibit"], ho, b))
        elif k == "initial":
            named.append("%s (%s): its holder «%s» matches casefile.json «beneficiary» «%s» only by an initial - whether "
                         "the name printed is the person's is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], ho, b, LISTED_LINK))
        elif k == "script":
            named.append("%s (%s): its holder «%s» stands in another script (%s) than casefile.json «beneficiary» (%s: "
                         "%s) - krokai compares no name across scripts; whether the name printed is the person's is "
                         "the attorney's reading; %s" % (
                             d["id"], d["exhibit"], ho, " / ".join(s.lower() for s in mine),
                             " / ".join(s.lower() for s in theirs), ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "none":
            named.append("%s (%s): its holder «%s» does not name casefile.json «beneficiary» (%s) whole or by its "
                         "initials - a license held by a business or by another person: whose license it is, is the "
                         "attorney's reading - read the holder in its slice; %s" % (
                             d["id"], d["exhibit"], ho, ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "empty":
            empty.append(d)
    if empty:
        named.append("%s: no holder banked - the name each license prints as holding it (the person, or a business) "
                     "is not set beside casefile.json «beneficiary»: re-bank each with `--set \"holder=<as printed>\"`"
                     % ", ".join("%s (%s)" % (d["id"], d["exhibit"]) for d in empty))


def _member_lines(rep, anchors, bene, how):
    """K440r2 (K440q D7): the «listed» lines of a membership's member - the name the record prints as the member, as
    banked (`criteria._holder_how` matched it: a company's membership naming the person as its representative reads
    «with») - in the membership's own words (ledger E-1648). Silent when the member is casefile.json «beneficiary» whole
    and alone; a 🟡 line, never a verdict, otherwise. The AAO: «neither of these certificates were issued to the
    Beneficiary» (MAY282026_03B5203 p.4); a corporate membership's certificate prints the organization's name (an
    association's own manual, read 2026-12-27: «the member is the organization: its name goes on the certificate»).
    K440p's NIW sample banks a corporate membership (F-008) whose holder is a vocabulary value only. Memberships with no
    member banked share ONE line, as licenses with no holder do: every membership banked before K440r2 lacks it."""
    named = rep["named"]
    if not bene:
        rep["searched"].append("the members of %d membership(s) were set beside no name: casefile.json «beneficiary» is "
                               "empty" % len(anchors))
        return
    rep["searched"].append("the members of %d membership(s) for casefile.json «beneficiary» (%s; a member that is the "
                           "person's name whole and alone is silent - beside other words, by an initial only, in another "
                           "script, not at all or not banked is named)" % (len(anchors), ", ".join("«%s»" % b
                                                                                                  for b in bene)))
    empty = []
    for d in anchors:
        k, b, mine, theirs = how.get(d["id"]) or ("whole", "", (), ())
        me = d["values"].get("member") or ""
        if k == "with":
            named.append("%s (%s): its member «%s» names casefile.json «beneficiary» «%s» beside other words - a "
                         "company's or an institution's membership naming the person as its representative, or the "
                         "person with a title: whose membership it is, is the attorney's reading - read the member in "
                         "its slice" % (d["id"], d["exhibit"], me, b))
        elif k == "initial":
            named.append("%s (%s): its member «%s» matches casefile.json «beneficiary» «%s» only by an initial - whether "
                         "the name printed is the person's is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], me, b, LISTED_LINK))
        elif k == "script":
            named.append("%s (%s): its member «%s» stands in another script (%s) than casefile.json «beneficiary» (%s: "
                         "%s) - krokai compares no name across scripts; whether the name printed is the person's is "
                         "the attorney's reading; %s" % (
                             d["id"], d["exhibit"], me, " / ".join(s.lower() for s in mine),
                             " / ".join(s.lower() for s in theirs), ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "none":
            named.append("%s (%s): its member «%s» does not name casefile.json «beneficiary» (%s) whole or by its "
                         "initials - a membership held by a company, an institution or another person: whose membership "
                         "it is, is the attorney's reading - read the member in its slice; %s" % (
                             d["id"], d["exhibit"], me, ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "empty":
            empty.append(d)
    if empty:
        named.append("%s: no member banked - the name each record prints as the member (the person, or a company) is "
                     "not set beside casefile.json «beneficiary»: re-bank each with `--set \"member=<as printed>\"`"
                     % ", ".join("%s (%s)" % (d["id"], d["exhibit"]) for d in empty))


def _recipient_lines(rep, anchors, bene, how):
    """K440u (K440t D5): the «listed» lines of a recognition's recipient - the name its record prints as the recipient,
    as banked (`criteria._holder_how` matched it: a team, an employer or co-recipients named beside the person read
    «with») - in the recognition's own words (ledger E-1648). Silent when the recipient is casefile.json «beneficiary»
    whole and alone; a 🟡 line, never a verdict, otherwise. The AAO: «Many of the media articles , however, do not
    mention the Petitioner by name» (SEP112026_01B5203, re-opened by K440t); EB-1A's guide reads a team award by whether
    the person is one of its recipients (6 USCIS-PM F.2(B)(1)). Recognitions with no recipient banked share ONE line:
    every recognition banked before K440u lacks it."""
    named = rep["named"]
    if not bene:
        rep["searched"].append("the recipients of %d recognition(s) were set beside no name: casefile.json "
                               "«beneficiary» is empty" % len(anchors))
        return
    rep["searched"].append("the recipients of %d recognition(s) for casefile.json «beneficiary» (%s; a recipient that is "
                           "the person's name whole and alone is silent - beside other words, by an initial only, in "
                           "another script, not at all or not banked is named)" % (
                               len(anchors), ", ".join("«%s»" % b for b in bene)))
    empty = []
    for d in anchors:
        k, b, mine, theirs = how.get(d["id"]) or ("whole", "", (), ())
        me = d["values"].get("recipient") or ""
        if k == "with":
            named.append("%s (%s): its recipient «%s» names casefile.json «beneficiary» «%s» beside other words - a "
                         "team, an employer or co-recipients named with the person: whose recognition it is, and the "
                         "person's part in it, is the attorney's reading - read the recipient in its slice"
                         % (d["id"], d["exhibit"], me, b))
        elif k == "initial":
            named.append("%s (%s): its recipient «%s» matches casefile.json «beneficiary» «%s» only by an initial - "
                         "whether the name printed is the person's is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], me, b, LISTED_LINK))
        elif k == "script":
            named.append("%s (%s): its recipient «%s» stands in another script (%s) than casefile.json «beneficiary» "
                         "(%s: %s) - krokai compares no name across scripts; whether the name printed is the person's "
                         "is the attorney's reading; %s" % (
                             d["id"], d["exhibit"], me, " / ".join(s.lower() for s in mine),
                             " / ".join(s.lower() for s in theirs), ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "none":
            named.append("%s (%s): its recipient «%s» does not name casefile.json «beneficiary» (%s) whole or by its "
                         "initials - a recognition of a team, an employer, a product or another person: whose "
                         "recognition it is, is the attorney's reading - read the recipient in its slice; %s" % (
                             d["id"], d["exhibit"], me, ", ".join("«%s»" % x for x in bene), LISTED_LINK))
        elif k == "empty":
            empty.append(d)
    if empty:
        named.append("%s: no recipient banked - the name each record prints as the recipient (the person, a team or a "
                     "company) is not set beside casefile.json «beneficiary»: re-bank each with "
                     "`--set \"recipient=<as printed>\"`" % ", ".join("%s (%s)" % (d["id"], d["exhibit"])
                                                                      for d in empty))


SAME_SHOW_END = "one show or one work in two facts - a work may travel to two shows; one show counts once - read both"


def _same_show_lines(rep, anc, anchors):
    """K439o2 (K439n2 D10): one 🟡 lead per pair of anchors whose venue names fold to one and whose runs overlap, or
    whose works fold to one (case and spaces aside, `_fold`) - a review banked as a second display, a work that
    travelled, one show banked from two documents. A pair with no run banked is not compared by run. Never a verdict
    and never the exit code: which display a record belongs to is the attorney's reading."""
    ven = next((a["id"] for a in anc["attrs"] if a.get("noun") and a.get("type") == "text"), None)
    run = next((a for a in anc["attrs"] if a.get("type") in ("date", "period")), None)
    rows = []
    for d in anchors:
        v = d["values"]
        rv = (v.get(run["id"]) or "") if run else ""
        sp = (span(rv) if run["type"] == "period" else _one(rv)) if rv else None
        rows.append((d, _fold(v.get(ven)) if ven else "", rv, sp, _fold(v.get("work"))))
    for i, (a, va, ra, sa, wa) in enumerate(rows):
        for b, vb, rb, sb, wb in rows[i + 1:]:
            venue = bool(va) and va == vb
            overlap = venue and sa is not None and sb is not None and sa[0] <= sb[1] and sb[0] <= sa[1]
            work = bool(wa) and wa == wb
            if not (overlap or work):
                continue
            dates = "(%s, %s)" % (ra or "no run banked", rb or "no run banked")
            if work and venue:
                what = "the same work «%s» at the same venue «%s» %s" % (a["values"]["work"], a["values"][ven], dates)
            elif work:
                what = "the same work «%s» %s" % (a["values"]["work"], dates)
            else:
                what = "the same venue «%s» and runs that overlap %s" % (a["values"][ven], dates)
            rep["named"].append("%s (%s) and %s (%s): %s - %s" % (a["id"], a["exhibit"], b["id"], b["exhibit"], what,
                                                                  SAME_SHOW_END))
    rep["searched"].append("the venues and runs, and the works, of %d item(s) for one show or one work banked twice "
                           "(case and spaces aside - another spelling or language is not matched)" % len(anchors))


# K439r2 (K439q2 D7): the company suffixes the same-role lead sets aside - at a name's end, ООО (and its spelled-out
# form) at its start; a short list on purpose: «Example Robotics Inc.» and «Example Robotics» are one name to read,
# never one organization krokai decides
ORG_SUFFIXES = ("inc", "incorporated", "llc", "l l c", "ltd", "limited", "gmbh", "corp", "corporation", "ооо",
                "общество с ограниченной ответственностью")


def _org_fold(s):
    """An organization's name for the same-role lead: `_fold`, punctuation as spaces, then one company suffix
    (ORG_SUFFIXES) at its end - or ООО at its start - set aside while a word stays; another spelling or language is not
    matched."""
    t = re.sub(r"[\W_]+", " ", _fold(s)).strip()
    prev = None
    while prev != t:
        prev = t
        for suf in ORG_SUFFIXES:
            if t.endswith(" " + suf):
                t = t[:-len(suf) - 1].strip()
            if t.startswith(suf + " "):
                t = t[len(suf) + 1:].strip()
    return t


def _same_role_lines(rep, anc, anchors):
    """K439r2 (K439q2 D7): one 🟡 lead per pair of anchors whose organization names fold to one (`_org_fold`) and whose
    since..until overlap - an empty until still runs; an anchor with no start banked pairs on the name alone. One role
    banked from two records or under two spellings, or two roles held at once: which it is stays the attorney's
    reading, and the facts are never merged. Never a verdict and never the exit code."""
    org = next((a["id"] for a in anc["attrs"] if a.get("noun") and a.get("type") == "text"), None)
    st = next((a["id"] for a in anc["attrs"] if a.get("type") == "date"), None)
    noun, rows = anc["id"], []
    for d in anchors:
        v = d["values"]
        s = _one(v.get(st) or "") if st else None
        u = (v.get("until") or "").strip()
        e = _one(u) if u else None
        run = (s[0], e[1] if e else None) if s else None
        when = ("%s %s, %s" % (st, v[st], "until %s" % u if u else "no until")) if s else "no %s banked" % st
        title = (v.get("title") or "").strip()
        rows.append((d, _org_fold(v.get(org)) if org else "", run, ("«%s», %s" % (title, when)) if title else when))
    for i, (a, ka, ra, wa) in enumerate(rows):
        for b, kb, rb, wb in rows[i + 1:]:
            if not ka or ka != kb:
                continue
            if ra and rb and not (ra[0] <= (rb[1] or datetime.date.max) and rb[0] <= (ra[1] or datetime.date.max)):
                continue
            na, nb = a["values"][org], b["values"][org]
            what = ("the same organization «%s»" % na if _fold(na) == _fold(nb) else
                    "«%s» and «%s» - one name, case, punctuation and a company suffix aside" % (na, nb))
            dates = "dates that overlap" if ra and rb else "paired on the name alone"
            rep["named"].append("%s (%s) and %s (%s): %s, %s (%s; %s) - one %s in two facts, or two %ss held at once: "
                                "one %s counts once - read both" % (a["id"], a["exhibit"], b["id"], b["exhibit"], what,
                                                                    dates, wa, wb, noun, noun, noun))
    rep["searched"].append("the organizations and dates of %d %s(s) for one %s banked twice (an organization's name with "
                           "case, punctuation and a company suffix - Inc., LLC, Ltd., GmbH, Corp., ООО - aside; another "
                           "spelling or language is not matched)" % (len(anchors), noun, noun))


# K440l (K440k D3, ledger E-1648): the words of each slot's same-award lines - (the by-name noun, the name's noun, the
# thing counted once, the companion clause, the names searched, the by-name phrase). The credential's are K440f's,
# byte-identical (k440f's pins); a license banked twice is one license in two documents - the issuer's lookup or a
# renewal banked as a second license (K440k's sample m2: F-003, the license, and F-004, the issuer's lookup of it)
SAME_AWARD_WORDS = {
    "credential": ("institution", "award", "award", "a transcript or list of courses is its award's companion",
                   "the institutions and award names", "an institution's name"),
    "license": ("issuer", "name", "license", "the issuer's record of a license, a renewal among them, is its companion",
                "the issuers and names", "an issuer's name")}


def _same_award_lines(rep, anc, anchors):
    """K440f (K440e D4): two anchors whose institutions fold to one (`_org_fold`: case, punctuation and a company
    suffix aside) and whose award names fold to one (`_fold`) - one 🟡 lead per pair: one award in two documents (a
    diploma and its transcript, banked as two awards) or two awards of one name; a transcript or list of courses is its
    award's companion (the criterion's companions bound by fact, each with its ready command). 8 C.F.R. §
    204.5(k)(3)(ii)(A) asks the official academic record of an award; MAR082021_01B5203 names diplomas, transcripts
    and other documents describing the coursework as the official documents beside each other. Never a merge, never
    which document counts - read both. K440l (K440k D3): the words are the slot's own (`SAME_AWARD_WORDS`) - a license
    and its issuer's record, a renewal among them, banked as two licenses read in the license's words."""
    org = next((a["id"] for a in anc["attrs"] if a.get("noun") and a.get("type") == "text"), None)
    words = SAME_AWARD_WORDS.get(anc["id"])
    if org is None or words is None:
        return
    noun, nm, thing, clause, names, phrase = words
    by_fact = [s for s in rep["slots"] if s["kind"] == "companion" and s.get("per") == "anchor"]
    rows = [(d, _org_fold(d["values"].get(org)), _fold(d["values"].get("name"))) for d in anchors]
    for i, (a, ka, na) in enumerate(rows):
        for b, kb, nb in rows[i + 1:]:
            if not ka or not na or ka != kb or na != nb:
                continue
            if a["exhibit"] == b["exhibit"]:
                # K440f: measured on K440d's sample m4 - a diploma banked once for both questions (F-008) beside the
                # same slice banked for this criterion alone (F-002) read «one award in two documents?»: one exhibit
                rep["named"].append("%s (%s) and %s (%s): the same %s «%s» and the same %s «%s», both from %s - one "
                                    "document banked twice for one %s: one fact holds it - read both"
                                    % (a["id"], a["exhibit"], b["id"], b["exhibit"], noun, a["values"][org], nm,
                                       a["values"]["name"], a["exhibit"], thing))
                continue
            how = "; ".join(command(rep["criterion"], s, anc, for_id=a["id"], optional=False) for s in by_fact)
            rep["named"].append("%s (%s) and %s (%s): the same %s «%s» and the same %s «%s» - one %s in two documents? "
                                "%s%s; two %ss of one name stay two facts - read both"
                                % (a["id"], a["exhibit"], b["id"], b["exhibit"], noun, a["values"][org], nm,
                                   a["values"]["name"], thing, clause, (": " + how) if how else "", thing))
    rep["searched"].append("%s of %d %s(s) for one %s banked twice (%s with case, punctuation and a company suffix "
                           "aside; another spelling or language is not matched)" % (names, len(anchors), anc["id"],
                                                                                    thing, phrase))


def _one_document_lines(rep, cat, crit_id, anc, anchors, bank):
    """K440f (K440e D1): an anchor fact of this criterion beside the anchor facts of the OTHER criteria whose anchor
    carries the check one-document too - two facts banked from one exhibit, one slice inside the other (spacing and
    case aside), one in each slot: one 🟡 line per pair naming one document read for two questions and the comma list
    that banks it in both slots as ONE fact; a key both slots declare whose two values differ is named. The questions
    stay apart - 8 C.F.R. § 204.5(k)(3)(i)(A) and (ii)(A) each ask an official academic record, and the AAO reads
    them apart (one met, the other not: FEB252025_05B5203, JAN072026_02B5203): never «one answer», never which counts.
    A fact banked once in both slots reads no line."""
    here = (crit_id, anc["id"])
    order = [h for h, _c in holders(cat)]                # the base first, then the criteria - the comma list's order
    others = []
    for oc in order:
        if oc == crit_id:
            continue
        oa = anchor_of(slots_of(cat, oc))
        if oa is not None and "one-document" in oa["checks"]:
            others.append((oc, oa))
    if not others or not anchors:
        return
    for oc, oa in others:
        there = (oc, oa["id"])
        both = ",".join("%s/%s" % p for p in sorted((here, there), key=lambda p: order.index(p[0])
                                                     if p[0] in order else len(order)))
        keys = [a["id"] for a in anc["attrs"] if any(b["id"] == a["id"] for b in oa["attrs"])]
        n = 0
        for d in anchors:
            if there in placements(bank.get(d["id"]) or {}, cat):
                continue                                 # one fact in both slots - nothing to name
            mine = " ".join((d.get("slice") or "").split()).casefold()
            for fid in sorted(bank or {}):
                e = bank[fid]
                if fid == d["id"] or (e.get("exhibit") or "?") != d["exhibit"]:
                    continue
                pl = placements(e, cat)
                if there not in pl or here in pl:
                    continue
                n += 1
                theirs = " ".join((e.get("slice") or "").split()).casefold()
                if not mine or not theirs or (mine not in theirs and theirs not in mine):
                    continue
                diff = ["«%s» %s here, %s there" % (k, d["values"].get(k), (e.get(_key(k)) or "").strip())
                        for k in keys if d["values"].get(k) and (e.get(_key(k)) or "").strip()
                        and d["values"][k] != (e.get(_key(k)) or "").strip()]
                rep["named"].append("%s (%s) and %s (%s): one slice of one exhibit banked twice - as %s/%s here and "
                                    "as %s/%s: one document read for two questions; one fact holds both slots: "
                                    "--slot %s%s - each question stays its own" % (
                                        d["id"], d["exhibit"], fid, e.get("exhibit") or "?", crit_id, anc["id"], oc,
                                        oa["id"], both, (" (%s)" % "; ".join(diff)) if diff else ""))
        rep["searched"].append("the slices of %d %s(s) beside the %d fact(s) of the same exhibits banked as %s/%s, for "
                               "one document banked twice (one slice inside the other)" % (len(anchors), anc["id"], n,
                                                                                         oc, oa["id"]))


def _measures_lines(rep, anc, anchors):
    """K439x2b (K439w D3, K439x2 E12): an anchor fact whose slice speaks of more than one measure (the measure
    vocabulary's slice words, VOCAB_RX) - one 🟡 line naming each measure with the words found and the measure banked.
    Measured on the K439w sample: a royalty statement printing units, downloads, streams and the artist's net receipts
    banked as one figure, and a settlement printing tickets, the gross and the artist's guarantee, read with no line.
    Which figure a sentence states, and what it counts, stays the attorney's reading; never the exit code."""
    m = next((a for a in anc["attrs"] if a.get("id") == "measure" and VOCAB_RX.get(a.get("vocab"))), None)
    if m is None:
        return
    rx, vals = VOCAB_RX[m["vocab"]], [v for v in VOCABS[m["vocab"]] if v in VOCAB_RX[m["vocab"]]]
    for d in anchors:
        text, hits = _fold(d.get("slice") or ""), []
        for v in vals:
            words = []
            for x in re.finditer(rx[v], text):
                if x.group(0) not in words:
                    words.append(x.group(0))
            if words:
                hits.append("%s (%s)" % (v, ", ".join("«%s»" % w for w in words[:3])))
        if len(hits) > 1:
            rep["named"].append("%s (%s): its slice speaks of several measures - %s - the measure banked is %s: which "
                                "figure each sentence states, and what it counts, is the attorney's reading" % (
                                    d["id"], d["exhibit"], ", ".join(hits), d["values"].get(m["id"]) or "not stated"))
    rep["searched"].append("the slices of %d %s(s) for the words of each measure (%s)" % (len(anchors), anc["id"],
                                                                                         ", ".join(vals)))


# K440l2 (K440k D6): the words of other kinds of documents than a license to practice or a certification - each kind
# with what printed its words: the AAO decisions K440k re-opened (read on disk by K440l2, each window in its work log)
# and I.C.E.'s certificate / certification table (credentialingexcellence.org, read live 2026-12-27: a certificate
# program «Provides instruction and training»; a certificate «of attendance or participation»). Matched on the folded
# slice (`_fold`); a closed table in code - another language, or a word no kind names, is not matched, and a hit is a
# lead, never which kind the document is.
_W, _E = r"(?<![^\W\d_])(?:", r")(?![^\W\d_])"
KIND_WORDS = (
    # APR082026_01B5203 p.3 «certificates of completion from workshops, training, or online classes that he
    # attended»; SEP112026_01B5203 p.3 «has completed a two-day Cerakote training course»; AUG172026_02B5203 p.3
    # «certificates for attending training courses and workshops». Bare «completed» and «class» are left out: a license
    # prints «having completed the requirements», a «Class A» license
    ("a course or training", re.compile(
        _W + r"courses?|trainings?|workshops?|seminars?|webinars?|online class(?:es)?|classes|certificates? of "
        r"(?:completion|attendance|participation)|completion certificates?|attended|attending|attendance" + _E)),
    # AUG172026_02B5203 p.3 «a business license for his restaurant ... A license to operate a business is not a license
    # to practice a profession»; MAY282026_03B5203 p.3 «its Texas Sales and Use Tax Permit»
    ("a business", re.compile(
        _W + r"operate (?:a|the|his|her|their|its) business|conduct(?:ing)? (?:a |the )?business|business licen[cs]es?|"
        r"trade licen[cs]es?|business tax|business registration|doing business as|d/b/a|sales (?:and use )?tax|"
        r"seller'?s permit" + _E)),
    # APR172025_06B5203 p.3 «a construction permit»; a work permit, an employment authorization - leave to work, not a
    # license to practice. The verb («permits the holder to») is not matched
    ("a permit", re.compile(
        _W + r"permits?(?!\s+(?:the|a|an|him|her|them|you|us|it|holders?|bearers?|licensees?)(?![^\W\d_]))|"
        r"employment authori[sz]ation" + _E)),
    # MAR262025_03B5203 p.4 «a Professional Identification Card» (no information on the requirements for its issuance)
    ("a card or pass", re.compile(
        _W + r"identity cards?|identification cards?|id cards?|badges?|union cards?|membership cards?|press cards?|"
        r"press pass(?:es)?|access pass(?:es)?|security pass(?:es)?|access cards?" + _E)),
    # JUN082026_01B5203 p.2-3 «an authorization for unescorted access to cargo issued by the Transportation Security
    # Administration (TSA)» - «merely an authorization to access certain secure cargo locations»
    ("an access authorization", re.compile(
        _W + r"unescorted access|access authori[sz]ations?|authori[sz]ation (?:for|to) (?:unescorted )?access|"
        r"authori[sz]ed to access|security clearances?|security threat assessments?" + _E)),
)


def _kind_lines(rep, cat, crit_id, anc, anchors):
    """K440l2 (K440k D6): an anchor fact whose slice holds the words of another kind of document (KIND_WORDS) - one 🟡
    lead per fact naming each kind with the words found, beside the criterion's own name and address. Measured on
    K440k's sample m2 at 37ea424: a 24-hour online course (C-5, «completed the online course») and a license «to operate
    a business» (C-6) read as licenses with no line; the AAO denied (C) on such documents (KIND_WORDS' notes). Which
    kind of document it is stays the attorney's reading; never a refusal, never the exit code."""
    if not anchors:
        return
    c = _crit(cat, crit_id) or {}
    what = "%s (%s)" % (c.get("label") or crit_id, c.get("address") or crit_id)
    for d in anchors:
        text, hits = _fold(d.get("slice") or ""), []
        for kind, rx in KIND_WORDS:
            words = []
            for x in rx.finditer(text):
                if x.group(0) not in words:
                    words.append(x.group(0))
            if words:
                hits.append("%s (%s)" % (kind, ", ".join("«%s»" % w for w in words[:3])))
        if hits:
            rep["named"].append("%s (%s): its slice holds the words of another kind of document - %s - beside %s: "
                                "which kind of document it is, is the attorney's reading - read its slice" % (
                                    d["id"], d["exhibit"], "; ".join(hits), what))
    rep["searched"].append("the slices of %d %s(s) for the words of other kinds of documents (%s; a closed word table - "
                           "another language or another word is not matched)" % (
                               len(anchors), anc["id"], ", ".join(k for k, _rx in KIND_WORDS)))


BODY_WORDS = (
    # APR092025_04B5203 (trade unions); 6 USCIS-PM F.2 names union membership among what does not suffice. A bare
    # «union» is left out: the American Geophysical Union, the International Astronomical Union, IUPAC and a
    # «non-union» line would read as unions. A union whose name says «Society of Professional ...» prints its local and
    # its federation (speea.org/about-speea, read 2026-12-27: «IFPTE Local 2001», «AFL-CIO»); «local 3,000 members» is
    # no local
    ("a union", re.compile(
        _W + r"(?:labou?r|trade|trades|craft|industrial|independent|professional) unions?|union (?:local|dues|card|"
        r"steward|shop|hall|contract)s?|local unions?|afl-cio|labou?r (?:organi[sz]ation|federation|congress)s?|"
        r"collective(?:ly)? (?:bargain(?:ing)?|agreements?|labou?r agreements?)|bargaining (?:unit|agent|"
        r"representative|right)s?|local \d{1,5}(?!\d)(?![.,]\d)" + _E)),
    # MAY282026_02B5203 (trade associations): a body whose members are companies
    ("a trade or industry association", re.compile(
        _W + r"(?:trade|industry) (?:associations?|organi[sz]ations?|groups?|bod(?:y|ies))|chambers? of commerce|"
        r"business (?:associations?|councils?)|employers'? (?:associations?|organi[sz]ations?|federations?)|"
        r"member (?:companies|firms|businesses)|associations? of (?:[^\W\d_]+ ){0,2}(?:companies|firms|"
        r"manufacturers|businesses|employers)" + _E)),
    # JUL252024_10B5203 (licensing agencies). «licensed», «licensure» and «registered» alone are left out: a
    # professional association's rules ask for a license («be a licensed Professional Engineer», ASCE's rules)
    ("a licensing or registration body", re.compile(
        _W + r"licens(?:ing|ure) (?:boards?|bod(?:y|ies)|authorit(?:y|ies)|agenc(?:y|ies)|councils?)|boards? of "
        r"(?:licensure|registration|examiners)|registration (?:boards?|bod(?:y|ies)|authorit(?:y|ies)|councils?|"
        r"laws?|acts?)|regulatory (?:boards?|bod(?:y|ies)|authorit(?:y|ies)|agenc(?:y|ies)|councils?)|regulat(?:es|ing) "
        r"the (?:practice|profession)|statutory (?:regulators?|bod(?:y|ies))|professional registration" + _E)),
    # K440q D6 (a network open for dues): open to anyone who pays - «open to all» alone is left out («open to all
    # members»), and so are dues and fees (every association charges them)
    ("a body open to anyone", re.compile(
        _W + r"open to (?:anyone|anybody|everyone|all who|all interested|the (?:general )?public|any (?:person|"
        r"individual))|anyone (?:can|may|who wishes to) (?:join|become a member)|no (?:formal )?(?:qualifications?|"
        r"requirements?|prerequisites?) (?:are |is )?(?:required|needed|necessary)|enthusiasts?|hobbyists?" + _E)),
)


def _body_lines(rep, cat, crit_id, slot, facts):
    """K440r2 (K440q D6): a membership's fact whose slice holds the words of another kind of body (BODY_WORDS) - one 🟡
    lead per fact naming each kind with the words found, beside the criterion's own name and address; read on the
    anchor's slices (the record that names the person) and on the association companion's (its own pages). Measured on
    K440p's NIW sample at 535f8e2: a registration «under the council's professional registration law» (F-006) and a
    network «open to students, professionals and enthusiasts» (F-003) read as memberships with no line. What the body
    is stays the attorney's reading; never a refusal, never the exit code."""
    if not facts:
        return
    c = _crit(cat, crit_id) or {}
    what = "%s (%s)" % (c.get("label") or crit_id, c.get("address") or crit_id)
    for d in facts:
        text, hits = _fold(d.get("slice") or ""), []
        for kind, rx in BODY_WORDS:
            words = []
            for x in rx.finditer(text):
                if x.group(0) not in words:
                    words.append(x.group(0))
            if words:
                hits.append("%s (%s)" % (kind, ", ".join("«%s»" % w for w in words[:3])))
        if hits:
            body = (d.get("values") or {}).get("association") or ""
            rep["named"].append("%s (%s): its slice holds the words of another kind of body - %s - beside %s: what "
                                "kind of body %s is, is the attorney's reading - read its slice" % (
                                    d["id"], d["exhibit"], "; ".join(hits), what,
                                    "«%s»" % body.strip() if body.strip() else "the association"))
    rep["searched"].append("the slices of %d %s fact(s) for the words of other kinds of bodies (%s; a closed word table "
                           "- another language or another word is not matched)" % (
                               len(facts), slot["id"], ", ".join(k for k, _rx in BODY_WORDS)))


def _same_work_lines(rep, anc, anchors):
    """K439x2b (K439w D7, K439x2 E11): one 🟡 lead per work - anchors whose work titles fold to one (case, punctuation
    and quotation marks aside) and whose measure is the same - naming each fact's period, territory and source. One
    figure banked from several records, or figures of one work for other periods or places: which it is stays the
    attorney's reading, and the facts are never merged. One line per work, not per pair: measured on the K439w sample,
    one film's four box office records made six pair lines. Never «differs», never the exit code."""
    ids = {a.get("id"): a for a in anc["attrs"]}
    if (ids.get("work") or {}).get("type") != "text" or (ids.get("measure") or {}).get("type") != "vocab":
        return
    groups = {}
    for d in anchors:
        v = d["values"]
        k = re.sub(r"[\W_]+", " ", _fold(v.get("work"))).strip()
        if k and v.get("measure"):
            groups.setdefault((k, v["measure"]), []).append(d)
    for (_k, meas), ds in sorted(groups.items(), key=lambda kv: kv[1][0]["id"]):
        if len(ds) < 2:
            continue
        each = "; ".join("%s %s" % (d["id"], ", ".join("%s %s" % (a, d["values"][a]) if d["values"].get(a) else
                                                         "no %s banked" % a for a in ("period", "territory", "source")
                                                         if a in ids)) for d in ds)
        rep["named"].append("%s: one work «%s», one measure %s (%s) - one figure banked from several records, or figures "
                            "of one work for other periods or places: each figure counts once - read them together" % (
                                ", ".join("%s (%s)" % (d["id"], d["exhibit"]) for d in ds),
                                ds[0]["values"]["work"].strip(), meas, each))
    rep["searched"].append("the works and measures of %d %s(s) for one figure banked twice (a work's title with case, "
                           "punctuation and quotation marks aside; another spelling or language is not matched)"
                           % (len(anchors), anc["id"]))


def territory_slots(cats):
    """K439x2b (K439x2 E13): {"<criterion>/<slot>"} of every slot (in any category of `cats`) whose facts carry a text
    attribute «territory» - the place a figure covers; `check`'s sentence reading (`facts.check_docs`, through its
    caller) sets it beside a sentence part's «worldwide». The data decides which slots, never a criterion id."""
    out = set()
    for cat in cats:
        for cid, _c in holders(cat):
            sl = slots_of(cat, cid)
            anc = anchor_of(sl)
            for s in sl:
                if any(a.get("id") == "territory" and a.get("type") == "text" for a in attrs_of(s, anc)):
                    out.add("%s/%s" % (cid, s["id"]))
    return out


def _web_of(anc, d):
    """K439o2 (K439n2 D9): [(attribute id, value)] of an anchor fact's values that name a web display - each vocabulary's
    web values (WEB_VALUES); [] when none."""
    return [(a["id"], d["values"].get(a["id"])) for a in anc["attrs"]
            if a.get("vocab") in WEB_VALUES and d["values"].get(a["id"]) in WEB_VALUES[a["vocab"]]]


def _leads(rep, anc, anchors, seen, maps):
    """K439g2 (K439f D6 a-c): leads beside the items - the byline as the beneficiary, one text in two exhibits, a web
    item's capture record. The caller reads casefile.json «beneficiary», matches the bylines and compares the texts
    (`criteria._slot_seen`): this layer imports neither the letters register nor the letters' detector (a K194 cycle -
    both import this module). The capture line is the evidence record's own (`maps[2]`). Each lead is a 🟡 line ending
    in what to read; what was searched goes to rep["searched"], printed under them - a lead is never a verdict, and
    none moves an exit code."""
    chk, named = anc["checks"], rep["named"]
    end = (seen or {}).get("end") or "read both"
    exs = {}
    for d in anchors:
        exs.setdefault(d["exhibit"], []).append(d["id"])
    if "byline" in chk and seen is not None and "bene" in seen:
        withau = [d for d in anchors if d["values"].get("author")]
        if not seen["bene"]:
            if withau:
                rep["searched"].append("the bylines of %d item(s) were set beside no name: casefile.json «beneficiary» is "
                                "empty" % len(withau))
        else:
            rep["searched"].append("the bylines of %d item(s) for casefile.json «beneficiary» (%s; each word whole or as "
                            "its initial - another script or spelling is not matched)" % (
                                len(withau), ", ".join("«%s»" % b for b in seen["bene"])))
            for d in withau:
                b = (seen.get("bylines") or {}).get(d["id"])
                if b:
                    named.append("%s (%s): its byline «%s» names the beneficiary («%s», casefile.json «beneficiary») "
                                 "- whether a piece by the person counts here is the attorney's reading - %s"
                                 % (d["id"], d["exhibit"], d["values"]["author"], b, end))
    lst = (seen or {}).get("listed")
    if "listed" in chk and lst is not None:
        _listed_lines(rep, anchors, lst, anc)
    t = (seen or {}).get("texts")
    if "same-text" in chk and t is not None:
        nr = t.get("not_read") or []
        rep["searched"].append("the texts of %d item exhibit(s) for runs of %d+ shared words%s%s" % (
            t.get("read", 0), t.get("fire") or 0, (" (%d not read: %s)" % (len(nr), ", ".join(
                "%s - %s" % x for x in nr[:4]))) if nr else "", (" (%s)" % t["error"]) if t.get("error") else ""))
        for p in t.get("pairs") or ():
            both = "%s (%s) and %s (%s)" % ("/".join(exs.get(p["a"], ["?"])), p["a"], "/".join(exs.get(p["b"], ["?"])),
                                            p["b"])
            how = ("hold %d%% of the shorter text's words in the same order" % round(100 * p["order"])
                   if p["order"] >= (t.get("same") or 1) else
                   "share a run of %d words («%s»)" % (p["longest"], p["run"]))
            # K439m (ledger E-1648): the words of both criteria that take it - an article's preprint and its journal
            # version (K439l2 D4) beside published material's reprints
            named.append("%s: their texts %s - one text in two exhibits (a reprint, a press release, a syndicated copy, "
                         "a preprint and its published version); whether each counts on its own is the attorney's "
                         "reading - read both" % (both, how))
    if "same-show" in chk:
        _same_show_lines(rep, anc, anchors)
    if "same-role" in chk:
        _same_role_lines(rep, anc, anchors)
    if "same-award" in chk:                     # K440f (K440e D4): one award in two documents
        _same_award_lines(rep, anc, anchors)
    if "one-measure" in chk:                    # K439x2b (K439x2 E12): on an anchor, a per-fact reading of its slice
        _measures_lines(rep, anc, anchors)
    if "same-work" in chk:
        _same_work_lines(rep, anc, anchors)
    if "statements" in chk:                     # K440x2 (K440w D2): the endeavor's statements side by side
        _statements_lines(rep, anc, anchors)
    if "captured" in chk:
        live = maps[2] if len(maps) > 2 else {}
        web = [d for d in anchors if _web_of(anc, d)]
        if web:
            rep["searched"].append("the evidence record for a `krokai capture` line under %d web item(s) (%s)" % (
                len(web), "; ".join("%s %s" % (a["id"], " / ".join(WEB_VALUES[a["vocab"]])) for a in anc["attrs"]
                                    if a.get("vocab") in WEB_VALUES)))
        da = next((a for a in anc["attrs"] if a.get("type") in ("date", "period")), None)
        for d in web:
            cap = _capture_of(d["sha256"], live)
            if cap is None:
                named.append("%s (%s, %s): its file has no capture record - its address and the day it was "
                             "read rest on the copy you saved (`krokai capture <its address>` keeps the page with "
                             "both; a page saved from a browser: `krokai evidence add <file> --origin agent`)"
                             % (d["id"], d["exhibit"], ", ".join("%s %s" % x for x in _web_of(anc, d))))
                continue
            v = d["values"].get(da["id"]) if da else ""
            sp = span(v) if da and da.get("type") == "period" else _one(v)
            if not sp:
                continue                                       # no date banked: the needed-values line names it
            if da.get("type") == "period" and sp[0] != sp[1]:
                continue                       # K439o2 (D9): a run - a show's page dates its notice, never its run
            own = cap.get("page_dates") or []
            days = [_one(x.get("date")) for x in own]
            if any(x and sp[0] <= x[0] <= sp[1] for x in days):
                continue
            states = ", ".join("%s %s (%s)" % (x.get("role"), x.get("value"), x.get("where")) for x in own) or (
                "no date of its own%s" % ((" - %s" % cap["page_dates_note"]) if cap.get("page_dates_note") else ""))
            named.append("%s (%s): dated %s - the page's own markup states %s (`krokai capture` of %s, %s) - which day "
                         "the item ran is the attorney's reading" % (d["id"], d["exhibit"], v, states,
                                                                    cap.get("final_url") or cap.get("url") or "?",
                                                                    cap.get("captured_at") or cap.get("at") or "?"))


def _dated(anc, values):
    """K377 part 2: an anchor's date in a listing - the value of its first date or period attribute (a membership's
    «since», a role's «period»; «date» on every slot before them), «undated» when it holds none - never a guess."""
    for a in (anc or {}).get("attrs") or ({"id": "date", "type": "date"},):
        if a.get("type") in ("date", "period") and values.get(a.get("id")):
            return values[a["id"]]
    return "undated"


def anchor_years(cat, crit_id, bank):
    """K439z4 (K439z D2): [{"id", "exhibit", "shown", "span"}] of the facts banked in a criterion's ANCHOR slot - what
    it counts (an award, an article, a role) - each dated by its since / until where the anchor declares both, else by
    its first date or period attribute (`_dated`'s choice), read through `span`. «shown» is the value as banked
    («since 2015», «2019-2021»; "" when none); «span» (first day, last day), None for no date banked or a value the
    calendar does not read - never guessed. Companions' dates are not read here: they date a document about the anchor
    (a later article, a letter, a figure), not the anchor. [] when the criterion has no slots.
    Why: step two weighs acclaim kept up over time (6 USCIS-PM F.2(A)(1), read live 2026-12-26: «no definitive time
    frame»), and nothing set an argued criterion's years side by side - evidence clustered before the filing read as
    evidence that ran to it. `criteria._year_lines` lists them, never a window or a word on a gap."""
    sl = slots_of(cat, crit_id)
    anc = anchor_of(sl) if sl else None
    if anc is None:
        return []
    attrs = attrs_of(anc, anc)
    ids = {a["id"] for a in attrs}
    first = next((a["id"] for a in attrs if a.get("type") in ("date", "period")), None)
    out = []
    for fid in sorted(bank or {}):
        e = bank[fid]
        if anc["id"] not in [s for c, s in placements(e, cat) if c == crit_id]:
            continue
        d = _fact(fid, e, attrs)
        v = d["values"]
        if {"since", "until"} <= ids and (v.get("since") or v.get("until")):
            a, b = v.get("since") or "", v.get("until") or ""
            sa, sb = span(a) if a else None, span(b) if b else None
            if a and b:
                sp = (sa[0], sb[1]) if sa and sb and sa[0] <= sb[1] else None
                shown = "%s..%s" % (a, b)
            elif a:
                sp, shown = sa, "since %s" % a
            else:
                sp, shown = sb, "until %s" % b
        else:
            val = v.get(first) if first else ""
            sp, shown = (span(val) if val else None), val or ""
        out.append({"id": fid, "exhibit": d["exhibit"], "shown": shown, "span": sp})
    return out


def not_asked(slot, d):
    """K439i (K439h D2): (attribute, value) when the companion `slot` is not asked for the anchor fact `d` - its value
    of a «not_for» attribute is one of the listed values - else None. A fact banked there anyway is read as any other."""
    nf = slot.get("not_for")
    if not isinstance(nf, dict):
        return None
    for k, vals in sorted(nf.items()):
        v = (d.get("values") or {}).get(k)
        if v and isinstance(vals, list) and v in vals:
            return k, v
    return None


def off_route(slot, routes):
    """K440c4 (K440c2 L2): the base routes the sections declare, when none of them is a route the slot is asked on (its
    «routes»), else None. `routes`: the declared routes as the caller read them (`criteria.base_routes`); None or []
    when no section declares one - the slot is asked then, as before. A fact banked in the slot anyway is read as any
    other. Measured on K440a's sample (m2) at fb45dc6: with its base section declaring the degree route (8 C.F.R. §
    204.5(k)(3)(i)(A), a U.S. advanced degree or its foreign equivalent - no years of experience in its words), each degree
    still read «nothing is banked in «The job after the degree ...» for it» and asked the client for every job; the
    five years are (k)(3)(i)(B)'s."""
    mine = [r for r in slot.get("routes") or () if isinstance(r, str) and r]
    if not mine or not routes:
        return None
    return None if set(mine) & set(routes) else list(routes)


def _ask(slot, its, anc=None):
    def one(m):
        k = m.group(1)
        if k == "dates":
            return ", ".join(_dated(anc, i["values"]) for i in its)
        return next((i["values"].get(k) for i in its if i["values"].get(k)), "<%s>" % k)
    return _PLACE_RX.sub(one, slot["question"])


def _by_name(rep, s, anc, b, facts, attrs, maps, info):
    named, crit_id = rep["named"], rep["criterion"]
    anchors = rep["anchors"]
    noun = b.get("noun") or b["id"]
    keys = sorted({_fold(i["values"].get(b["id"])) for i in anchors if i["values"].get(b["id"])})
    # K439g (K439f D3): a slot that declares «peer» holds other outlets' figures in an outlet's dossier (its own: no
    # peer) - each peer's figures are held to the items' dates apart from the outlet's own, and named by their outlet;
    # «provider» - who measured an independent figure. A slot without them (scholarly articles' audience) reads as before
    peers = any(a["id"] == "peer" for a in s["attrs"])
    provs = any(a["id"] == "provider" for a in s["attrs"])
    peer_of = (lambda c: (c["values"].get("peer") or "") if peers else "")     # noqa: E731
    # K439i2 (K439h D3): a slot that declares no «measure» holds a body's DESCRIPTION, not a figure - judging's
    # profile, the journal's or the conference's own page on its field and how it picks its reviewers (AAO
    # NOV172026_02B2203 p.6: journals' websites soliciting reviewers generally). Its covers lines speak of the
    # description and name a page for a later year than the act (today's page for an earlier act); the figure words
    # read as if a description were a count (ledger E-1648: a borrowed check keeps its first criterion's noun)
    figured = any(a["id"] == "measure" for a in s["attrs"])
    for k in keys:
        its = [i for i in anchors if _fold(i["values"].get(b["id"])) == k]
        cs = [c for c in facts if _fold(c["values"].get(b["id"])) == k]
        label = its[0]["values"][b["id"]]
        info["groups"].append({"key": k, "label": label, "anchors": its, "facts": cs})
        for c in cs:
            where = "%s, the figure of «%s»" % (label, peer_of(c)) if peer_of(c) else label
            _look(c, [a for a in attrs if a is not b], where, named, maps, fix="%s/%s" % (crit_id, s["id"]))
            if "covers" in s["checks"] and c["values"].get("measure") not in NO_FIGURE and not c["values"].get("period"):
                named.append("%s (%s): the period the %s is for is not stated (--set \"period=…\")"
                             % (c["id"], where, "figure" if figured else "description"))
            rel = c["values"].get("relation")
            if "independent" in s["checks"] and rel and rel != "independent" and _gives(s):
                # K440u (K440t D1, ledger E-1648): a recognition's giver - «the employer's statement - not an independent
                # measure» spoke of an outlet's figures; the giver's relation is what the giver is to the person (AAO
                # APR082026_01B5203 «beyond his former employer», MAR282025_06B5203 customers' letters, re-opened by
                # K440t) - the value as stated, never which givers count
                named.append("%s (%s): its relation to the person is stated as «%s», not independent - whether a "
                             "recognition from it reaches beyond that tie, to the industry or field, is the attorney's "
                             "reading" % (c["id"], where, rel))
            elif "independent" in s["checks"] and rel and rel != "independent":
                named.append("%s (%s): %s - not an independent measure" % (c["id"], where, _says(rel, noun)))
            if provs and rel == "independent" and not c["values"].get("provider"):
                named.append("%s (%s): an independent figure with no provider banked - who measured it is not stated "
                             "(--set \"provider=<as printed>\")" % (c["id"], where))
        nas = [not_asked(s, i) for i in its]
        if not cs and its and all(nas):     # K439m (K439l2 D6): every anchor of the name holds a not_for value
            info.setdefault("not_asked", {})[label] = [(i["id"], na) for i, na in zip(its, nas)]
            info["groups"][-1]["not_asked"] = True
            continue
        if not cs:
            named.append("%s: nothing is banked in «%s» for its %d %s(s) - the companion slot is empty"
                         % (label, s["label"], len(its), anc["id"]))
            rep["questions"].append(_ask(s, its, anc))
            continue
        if "same-unit" in s["checks"]:      # K439r2 (K439q2 D8): each anchor's unit beside the units its facts name
            _same_unit_lines(named, s, label, its, cs, noun)
        figs = [c for c in cs if c["values"].get("measure") not in NO_FIGURE]
        own = [c for c in figs if not peer_of(c)]
        if peers:
            if not figs:
                named.append("%s: only a statement of whom it is for (%s) - no count of its readers, viewers or "
                             "circulation is banked" % (label, ", ".join(c["id"] for c in cs)))
            elif not own:
                named.append("%s: its figures are other outlets' (%s) - none of its own is banked"
                             % (label, ", ".join(c["id"] for c in figs)))
            elif len(own) == len(figs):
                named.append("%s: its figures are its own (%s) - no other outlet's figure is banked beside them "
                             "(--set \"peer=<the other outlet>\")" % (label, ", ".join(c["id"] for c in own)))
        if "one-measure" in s["checks"]:
            ms = sorted({c["values"]["measure"] for c in figs if c["values"].get("measure")})
            if len(ms) > 1:
                named.append("%s: its figures count %s - different measures, never one count" % (label, ", ".join(
                    "%s (%s)" % (m, ", ".join(c["id"] for c in figs if c["values"].get("measure") == m)) for m in ms)))
        if "covers" in s["checks"] and not figured:
            _described(named, label, its, cs, noun)
        elif "covers" in s["checks"]:
            # K439o (K439n2 D7): the anchor's date reads through `span()` - an anchor dated by a range («March 3-April
            # 15, 2022» for an exhibition) must also be «covered» by a figure's period; a bare `_one()` dropped the
            # run silently. For a single-value date `span()` returns the same (first, last) tuple
            for p in [""] + sorted({peer_of(c) for c in figs} - {""}):
                dated = [(c, span(c["values"].get("period"))) for c in figs
                         if peer_of(c) == p and span(c["values"].get("period"))]
                for it in its:
                    d = span(it["values"].get("date"))
                    if not (d and dated and not any(sp[0] <= d[0] and d[1] <= sp[1] for _c, sp in dated)):
                        continue
                    were = ", ".join("%s (%s)" % (c["values"]["period"], c["id"]) for c, _sp in dated)
                    named.append("%s: no figure's period covers %s (%s) - the figures are for %s" % (
                        label, it["values"]["date"], it["id"], were) if not p else
                        "%s: no figure of «%s» covers %s (%s) - its figures are for %s" % (
                            label, p, it["values"]["date"], it["id"], were))
        if "fits-medium" in s["checks"]:      # K439g (K439f D4): each figure's measure beside the items' medium
            for c in figs:
                fit = MEDIA_OF.get(c["values"].get("measure"))
                off = [it for it in its if fit and it["values"].get("medium") not in (None, "", "other")
                       and it["values"]["medium"] not in fit]
                if off:
                    named.append("%s (%s): %s - a measure of %s items, not of %s; which figure is each item's is the "
                                 "attorney's reading" % (c["id"], "%s, the figure of «%s»" % (label, peer_of(c)) if
                                                         peer_of(c) else label, c["values"]["measure"],
                                                         " or ".join(fit), ", ".join("%s (%s)" % (
                                                             it["id"], it["values"]["medium"]) for it in off)))
    if "same-unit" in s["checks"]:
        units = sum(1 for g in info["groups"] if g["facts"] for i in g["anchors"]
                    if (i["values"].get("unit") or "").strip())
        if units:
            rep["searched"].append("the units of %d %s(s) beside the units their %ss' facts in «%s» speak of (case and "
                                   "spaces aside, one standing inside the other as whole words - another spelling or "
                                   "language is not matched)" % (units, anc["id"], noun, s["label"]))
    import difflib
    names = {_fold(i["values"].get(b["id"])): i["values"].get(b["id"]) for i in anchors if i["values"].get(b["id"])}
    for k in sorted({_fold(c["values"].get(b["id"])) for c in facts} - set(names)):
        if not k:
            continue
        shown = next(c["values"].get(b["id"]) for c in facts if _fold(c["values"].get(b["id"])) == k)
        near = difflib.get_close_matches(k, list(names), n=1, cutoff=0.75)
        info["orphans"].append((shown, names[near[0]] if near else None))
        if near:
            named.append("«%s»: %s facts are banked under this name, and no %s names it - a misspelt name? the closest "
                         "%s name is «%s»" % (shown, s["id"], anc["id"], noun, names[near[0]]))
    rep["orphans"] += [o for o, _n in info["orphans"]]


def _unit_in(u, v):
    """K439r2: True when unit `u` and the unit `v` a fact speaks of are one - case and spaces aside, equal, or one
    standing inside the other as whole words («Robotics Lab» in «the Example Robotics Lab»)."""
    fu, fv = _fold(u), _fold(v)
    if not fu or not fv:
        return False
    return fu == fv or any(re.search(r"(?<!\w)%s(?!\w)" % re.escape(x), y) for x, y in ((fu, fv), (fv, fu)))


def _same_unit_lines(named, s, label, its, cs, noun):
    """K439r2 (K439q2 D8): a 🟡 line for each anchor whose unit (a division, a department, a laboratory, a committee)
    no fact of this by-name companion speaks of - they speak of other units, or of none (the whole body). Whether the
    standing banked is the unit's or the whole body's stays the attorney's reading; never a verdict on which counts."""
    for it in its:
        u = (it["values"].get("unit") or "").strip()
        if not u or any(_unit_in(u, c["values"].get("unit")) for c in cs):
            continue
        spoke = ["«%s» (%s)" % (c["values"]["unit"].strip(), c["id"]) for c in cs
                 if (c["values"].get("unit") or "").strip()]
        bare = [c["id"] for c in cs if not (c["values"].get("unit") or "").strip()]
        what = (["they speak of %s" % ", ".join(spoke)] if spoke else []) + (
            ["%s %s no unit" % (", ".join(bare), "names" if len(bare) == 1 else "name")] if bare else [])
        named.append("%s (%s): its unit «%s» - no fact in «%s» for %s speaks of it (%s): whether the standing banked is "
                     "the unit's or the whole %s's is the attorney's reading" % (
                         it["id"], it["exhibit"], u, s["label"], label, "; ".join(what), noun))


def _described(named, label, its, cs, noun="body"):
    """K439i2 (K439h D3): a body's own descriptions set beside the acts they serve - each act whose day no
    description's period covers is named: one line for the acts every description is LATER than (today's page for an
    earlier date - a page read now says what the body is now), one for the rest. What the body was on an act's day is
    the attorney's reading, never krokai's; nothing when no description holds a period (that is named per fact).
    K439m (ledger E-1648: a borrowed check keeps its first criterion's noun): `noun` - the name the companion is keyed
    by («body», «publication»); «an earlier date», never «an earlier act», so an article's venue reads in its words.
    K439o (K439n2 D7): the anchor's date reads through `span()` - a run («March 3-April 15, 2022») reads as (first,
    last) not as None; for a single-value date `span()` returns the same tuple `_one()` did."""
    dated = [(c, span(c["values"].get("period"))) for c in cs if span(c["values"].get("period"))]
    if not dated:
        return
    were = ", ".join("%s (%s)" % (c["values"]["period"], c["id"]) for c, _sp in dated)
    later, other = [], []
    for it in its:
        d = span(it["values"].get("date"))
        if not d or any(sp[0] <= d[0] and d[1] <= sp[1] for _c, sp in dated):
            continue
        (later if all(d[1] < sp[0] for _c, sp in dated) else other).append("%s (%s)" % (it["id"], it["values"]["date"]))
    if later:
        named.append("%s: its description is for %s - later than %s: today's page for an earlier date? what the %s "
                     "was then is the attorney's reading (an archived copy of that year's page)"
                     % (label, were, ", ".join(later), noun))
    if other:
        named.append("%s: no period of its description covers %s - it is for %s; what the %s was then is the "
                     "attorney's reading" % (label, ", ".join(other), were, noun))


def _statements_lines(rep, anc, anchors):
    """K440x2 (K440w D2): the anchor's statements of one proposed endeavor - more than one banked: each in date order
    with its date, the stage it was offered at and how it says the endeavor is to be furthered; two «through» values
    that differ: both named. Values only - two descriptions always differ in words, so no line compares «what»; whether
    they state one endeavor (a material change, or a clarification) is the attorney's reading."""
    named = rep["named"]
    if len(anchors) < 2:
        return
    rows = sorted(anchors, key=lambda d: (d["values"].get("date") or "9999", d["id"]))
    named.append("«%s» holds %d records, in date order: %s - whether they state one endeavor is the attorney's reading "
                 "(Matter of Dhanasar, 26 I&N Dec. 884, 889)" % (anc["label"], len(rows), "; ".join(
                     "%s (%s) %s, %s%s" % (d["id"], d["exhibit"], d["values"].get("date") or "no date",
                                           d["values"].get("stage") or "stage not stated",
                                           ", through %s" % d["values"]["through"] if d["values"].get("through")
                                           else "") for d in rows)))
    thr = [(d["id"], d["exhibit"], d["values"]["through"]) for d in rows if d["values"].get("through")]
    if len({t for _i, _e, t in thr}) > 1:
        named.append("the statements name different ways of furthering it: %s - how the endeavor is to be furthered is "
                     "part of what 6 USCIS-PM F.5(D)(3) asks; which statement the petition stands on is the attorney's "
                     "reading" % ", ".join("%s (%s) %s" % x for x in thr))


# K440x2 (K440w D5): a figure a slice prints - an amount, a count, a percentage; a bare year and a day after a month name
# are dates, never figures. Listing only: `check` holds each figure a draft cites to its slice
_FIGURE_RX = re.compile(r"(?<![\w.,$€£])(?:US\$|\$|€|£)?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|thousand|percent|%))?"
                        r"(?![\w])", re.I)
_YEAR_RX = re.compile(r"(?:19|20)\d\d")
_MONTH_BEFORE_RX = re.compile(r"\b(?:%s)[a-z]*\.?\s*$" % "|".join(m[:3] for m in _MONTHS), re.I)
OWN_SIDE = ("petitioner", "employer")
# K440z2 (K440z D3): per doc-kind vocabulary, the values that are the person's own document - the first prong's business
# plan (K440x2); a vocabulary not named here reads only the relation and the writer's kind
OWN_DOCS = {"impact-records": ("business-plan",),
            # K440z3 (K440z D3): the second prong's plan and the person's own statement
            "position-records": ("plan", "statement"),
            # K440z7 (K440z6 D4): the third prong's plan and the person's own statement
            "waiver-records": ("plan", "statement")}


def own_docs(slot):
    """K440z2 (K440z D3): the doc-kind values of a slot's vocabulary that read as the person's own side (OWN_DOCS)."""
    a = next((x for x in (slot or {}).get("attrs") or () if isinstance(x, dict) and x.get("id") == "doc-kind"), None)
    return OWN_DOCS.get((a or {}).get("vocab"), ())


def _own_figures(c, named, docs=()):
    """K440x2 (K440w D5): a record from the person's own side whose slice prints figures, named with them. K440z2:
    `docs` - the slot's own-document values (`own_docs`); on an anchor or a companion bound by fact alike."""
    v = c["values"]
    why = ("doc-kind %s" % v["doc-kind"] if v.get("doc-kind") and v["doc-kind"] in docs else
           "relation %s" % v["relation"] if v.get("relation") in OWN_SIDE else
           "writer kind the-person-or-own-company" if v.get("kind") == "the-person-or-own-company" else None)
    sl = c.get("slice") or ""
    # K440z3: a trailing comma is the sentence's («in 2025, to install» - K440z3's sample m2y printed «2025,» and
    # «2026,» as the plan's figures: the year test saw the comma)
    figs = [m.group(0).strip().rstrip(",") for m in _FIGURE_RX.finditer(sl)
            if not _YEAR_RX.fullmatch(m.group(0).strip().rstrip(","))
            and not _MONTH_BEFORE_RX.search(sl[max(0, m.start() - 12):m.start()])] if why else []
    figs = list(dict.fromkeys(figs))
    if figs:
        named.append("%s (%s): %s - the figures its slice prints (%s%s) rest on the person's own document; what a record "
                     "of others shows of them is the attorney's reading" % (
                         c["id"], c["exhibit"], why, ", ".join("«%s»" % f for f in figs[:6]),
                         ", ..." if len(figs) > 6 else ""))


def _anchor_record_lines(d, anc, letters, named):
    """K440z2 (K440z D3): three per-record checks a companion bound by fact runs (`_by_fact`), on an anchor's own fact -
    the second prong's records of the person's position are its anchor's facts, not a companion's. Read on main b456899
    before the build: an anchor's `independent` passed `data_problems` and printed nothing (only `_by_name` and
    `_by_fact` read it - no shipped anchor declared it), and `echo` / `own-figures` were refused on an anchor. Each line
    names the banked value, never a borrowed noun: `_says` puts the anchor's id in two relations' words («the grantor's
    statement about its own position», ledger E-1648)."""
    chk = anc["checks"]
    rel = d["values"].get("relation")
    if "independent" in chk and rel and rel != "independent":
        named.append("%s (%s): relation %s, as banked - not an independent source" % (d["id"], d["exhibit"], rel))
    if "own-figures" in chk:
        _own_figures(d, named, own_docs(anc))
    echo = [p for p in anc.get("echo") or () if isinstance(p, str) and p.strip()]
    said = _echoes(d, echo) if echo and _is_letter(d, anc["attrs"], letters) else []
    if said:
        named.append("%s (%s): a letter whose slice holds the criterion's own words (%s) - what it states beyond those "
                     "words is the attorney's reading" % (d["id"], d["exhibit"], ", ".join("«%s»" % p for p in said)))
    fac = d["values"].get("factor")
    if "role" in chk and fac in ROLE_FACTORS and not d["values"].get("role"):
        named.append("%s (%s): factor %s - no part of the person's own is banked (--set role=<the record's words for "
                     "it>); what the record says the person did is the attorney's reading (%s)"
                     % (d["id"], d["exhibit"], fac, ROLE_ADDRESS))
    if "conditions" in chk:
        _condition_lines(d, named)


# K440z4 (K440z D3): the factors whose records the «role» check reads - a record of success, a plan and progress are
# about work done or planned, where the guide asks for the person's part: a plan «the person developed, or played a
# significant role in developing», how the person «contributed to the development of the intellectual property», the
# person's «contribution to such growth» (6 USCIS-PM F.5(D)(3), (D)(6), read in K440y's copy); a degree and a record of
# others' interest speak of the person by what they are
ROLE_FACTORS = ("record-of-success", "plan", "progress")
ROLE_ADDRESS = "6 USCIS-PM F.5(D)(3), (D)(6)"
# K440z4 (K440z D3): a condition in a record's own words - read in its slice, never typed: the trap is the clause nobody
# noticed (both outside readings of K440z3 proposed a typed value; the anchor holds MAX_ATTRS attributes already). The
# Opus 4.7 agent counted the AAO's own wording in 84 decisions of 2026 («contingent» only); the records say «subject to»
# (K440y's sample: D-4 «subject to funding», D-15 «subject to the approval of the founder's immigrant petition»)
_CONDITION_RX = re.compile(r"(?<!\w)(?:subject to|contingent|conditioned (?:up)?on|conditional (?:up)?on|provided that"
                           r"|upon (?:the )?approval|pending (?:the )?approval)(?!\w)", re.I)
_IMMIGRATION_RX = re.compile(r"(?<!\w)(?:petitions?|immigrant|immigration|visas?|green card|permanent residen(?:t|ce)"
                             r"|uscis|i-140)(?!\w)", re.I)
# a clause ends at a semicolon, a blank line, or a full stop that is no initial («U.S. Citizenship and Immigration
# Services» stays whole) and no decimal point («$14.4 million»)
_END_RX = re.compile(r";|\n\s*\n|(?<!\b[A-Z])[.!?](?=\s+[A-Z0-9«\"(]|\s*$)")


def _condition_lines(d, named):
    """K440z4 (K440z D3): each condition clause the record's slice states - the sentence that holds a condition word,
    printed as the slice prints it; one naming the petition or an immigration step is named apart (6 USCIS-PM F.5(D)(6)
    speaks of an investment, a binding commitment to invest and a future intent to invest as different records). A
    lead, as body-words is: what the record commits to on that condition is the attorney's reading."""
    sl = d.get("slice") or ""
    seen = []
    ends = list(_END_RX.finditer(sl))
    for m in _CONDITION_RX.finditer(sl):
        a = max([e.end() for e in ends if e.end() <= m.start()], default=0)
        b = min([e.start() for e in ends if e.start() >= m.end()], default=len(sl))
        clause = " ".join(sl[a:b].split())
        if len(clause) > 200:
            clause = clause[:197].rstrip() + "..."
        if clause and clause not in seen:
            seen.append(clause)
    for clause in seen[:3]:
        if _IMMIGRATION_RX.search(clause):
            named.append("%s (%s): its slice states a condition that names the petition or an immigration step - «%s» "
                         "- what the record commits its writer to on that condition is the attorney's reading (6 "
                         "USCIS-PM F.5(D)(6))" % (d["id"], d["exhibit"], clause))
        else:
            named.append("%s (%s): its slice states a condition - «%s» - what the record commits its writer to on that "
                         "condition is the attorney's reading" % (d["id"], d["exhibit"], clause))


def _factor_lines(named, anc, anchors):
    """K440z4 (K440z D3): the factors of the guide no banked record of the position is read under - presence only, in
    the vocabulary's order («other» is no factor of the guide). JAN292026_01B5203 reads the factors one by one.
    K440z7 (K440z6 D8, D13): the anchor's own factor vocabulary, its skip set and address from FACTOR_READ (the third
    prong skips a shortage of workers too), each factor followed by its own addresses where the table holds them."""
    fr = FACTOR_READ.get(_factor_vocab(anc) or "")
    if not fr:
        return
    held = {d["values"].get("factor") for d in anchors}
    none = [f for f in VOCABS[_factor_vocab(anc)] if f not in fr["skip"] and f not in held]
    if anchors and none:
        named.append("factors of %s no record in «%s» is banked under: %s - presence only; what the records show of "
                     "each factor is the attorney's reading" % (fr["address"], anc["label"], ", ".join(
                         "%s (%s)" % (f, fr["at"][f]) if fr["at"].get(f) else f for f in none)))


def _commitment_lines(named, anc, anchors):
    """K440z4 (K440z D3): the records of interest or support (and any record banked with a commitment), side by side in
    date order with what each commits to as banked - unranked (K440z D9: never an order of strength); a record of
    interest or support with no commitment banked says so. Silent for a single record whose commitment is banked.
    K440z7 (K440z6 D8, D13): the factors, the noun and the address from FACTOR_READ - the third prong's records read
    under benefit-if-workers-available or urgency, with (D)(5)'s address."""
    fr = FACTOR_READ.get(_factor_vocab(anc) or "")
    if not fr:
        return
    recs = sorted((d for d in anchors if d["values"].get("factor") in fr["support"]
                   or d["values"].get("commitment")), key=lambda d: (d["values"].get("date") or "9999", d["id"]))
    if len(recs) < 2 and all(d["values"].get("commitment") for d in recs):
        return
    named.append("%s in «%s», in date order, with what each commits to as banked: %s - unranked; what each commits its "
                 "writer to, in its own words, is the attorney's reading (%s)" % (fr["noun"], anc["label"], " · ".join(
                     "%s (%s) %s %s" % (d["id"], d["exhibit"], d["values"].get("date") or "no date",
                                        d["values"].get("commitment") or "no commitment banked") for d in recs),
                                                                             fr["commit"]))


def _alone_line(named, anc, anchors):
    """K440z7b (K440z6 D8): every record of the anchor banked under the value FACTOR_READ names «alone» (the third
    prong's worker-shortage) - 6 USCIS-PM F.5(D)(3)'s sentence on evidence of a labor shortage in the person's
    occupation by itself (read in K440z6's copy). Silent with no record, or with one under any other value or none."""
    v = (FACTOR_READ.get(_factor_vocab(anc) or "") or {}).get("alone")
    if v and anchors and all(d["values"].get("factor") == v for d in anchors):
        named.append("every record in «%s» is banked under %s (%s) - 6 USCIS-PM F.5(D)(3) has a sentence on evidence "
                     "of a labor shortage in the person's occupation by itself; what the records show is the attorney's "
                     "reading" % (anc["label"], v, ", ".join("%s %s" % (d["id"], d["exhibit"]) for d in anchors)))


def _certification_line(named, anc, anchors):
    """K440z7b (K440z6 D8): the records read under the factor FACTOR_READ's «cert» names (impracticality) and the
    records of the kind it names (a labor certification), side by side with ids, exhibits, dates and relations, in
    date order - 6 USCIS-PM F.5(D)(3) speaks of both: whether it would be impractical to obtain a labor certification,
    and a person whose employer has applied or could apply to DOL for one (K440z6's copy). Never weighed; silent when
    one record alone is both (a labor certification offered under that factor has nothing beside it)."""
    fac, kind = (FACTOR_READ.get(_factor_vocab(anc) or "") or {}).get("cert") or (None, None)
    by_date = sorted(anchors, key=lambda d: (d["values"].get("date") or "9999", d["id"]))
    a = [d for d in by_date if fac and d["values"].get("factor") == fac]
    b = [d for d in by_date if kind and d["values"].get("doc-kind") == kind]
    if not (a and b) or len({d["id"] for d in a + b}) < 2:
        return

    def row(d):
        rel = d["values"].get("relation")
        return "%s (%s) %s %s" % (d["id"], d["exhibit"], d["values"].get("date") or "no date",
                                  "relation %s" % rel if rel else "no relation banked")
    named.append("records in «%s» read under %s: %s; banked there as %s: %s - 6 USCIS-PM F.5(D)(3) speaks of this "
                 "factor and of an employer's application to DOL for a labor certification - read both; what each "
                 "record shows is the attorney's reading" % (anc["label"], fac, " · ".join(row(d) for d in a), kind,
                                                            " · ".join(row(d) for d in b)))


def _where_anchor(cat, crit):
    """K440z7b (K440z6 D5): (criterion id, slot id) of the first anchor the criterion's `beside` names that holds a text
    «where» - the first prong's endeavor; None when no such anchor is named."""
    bl = (crit or {}).get("beside")
    for b in [bl] if isinstance(bl, dict) else bl if isinstance(bl, list) else ():
        pid, _sep, sid = str((b or {}).get("anchor") or "").partition("/") if isinstance(b, dict) else ("", "", "")
        a = anchor_of(slots_of(cat, pid)) if pid else None
        if a and a["id"] == sid and any(x.get("id") == "where" and x.get("type") == "text" for x in a["attrs"]):
            return pid, sid
    return None


def _places_line(named, anc, anchors, cat, crit, bank):
    """K440z7b (K440z6 D5, D8): the places the anchor's records name (its text «place»), each with its fact ids, beside
    the «where» values of the anchor its criterion's `beside` names (`_where_anchor`) - each in its own words, never
    «same» or «different»: whether one place stands for another is the attorney's reading. Silent when no record names
    a place."""
    def places(rows, attr):
        out = {}
        for d in rows:
            p = " ".join(str(d["values"].get(attr) or "").split())
            if p:
                out.setdefault(p if len(p) <= 80 else p[:77].rstrip() + "...", []).append(d["id"])
        return " · ".join("«%s» %s" % (p, ", ".join(ids)) for p, ids in out.items())
    mine = places(anchors, "place")
    w = _where_anchor(cat, crit) if mine else None
    if not w:
        return
    _a, rows = anchor_facts(cat, w[0], bank)
    named.append("the places the records in «%s» name: %s - beside %s's «where», as banked there: %s - each in its own "
                 "words; whether one place stands for another is the attorney's reading"
                 % (anc["label"], mine, w[0], places(rows, "where") or "none banked yet"))


def anchor_facts(cat, crit_id, bank):
    """K440z2 (K440z D6): (the anchor slot, the facts banked in it) of one criterion, each read as `report` reads it -
    for another criterion's view, read-only (`criteria.beside_lines`); (None, []) when the criterion has no anchor."""
    sl = slots_of(cat, crit_id)
    anc = anchor_of(sl) if sl else None
    if anc is None:
        return None, []
    return anc, [_fact(fid, bank[fid], attrs_of(anc, anc)) for fid in sorted(bank or {})
                 if (crit_id, anc["id"]) in placements(bank[fid], cat)]


def _gains_line(named, s, i, mine):
    """K440x2 (K440w D4): no record of one anchor names who gains beyond a company or its clients - the values named
    with the guide's address; what reaches beyond them is the attorney's reading."""
    g = [(c["id"], c["values"].get("gains")) for c in mine if c["values"].get("gains")]
    co = [x for x in g if x[1] in COMPANY_GAINS]
    if co and all(v in COMPANY_GAINS or v == "not-stated" for _f, v in g):
        rest = [f for f, v in g if v == "not-stated"] + [c["id"] for c in mine if not c["values"].get("gains")]
        named.append("%s (%s): no record banked for it in «%s» names who gains beyond a company or its clients (%s%s) "
                     "- 6 USCIS-PM F.5(D)(3) speaks of benefits to a company or its clients alone; what reaches beyond "
                     "them is the attorney's reading" % (i["id"], i["exhibit"], s["label"],
                                                         ", ".join("%s %s" % x for x in co),
                                                         "; %s not stated" % ", ".join(rest) if rest else ""))


def _is_letter(c, attrs, letters):
    """K439k (K439j D10): a fact read as a letter - sliced from a support statement a person registered, or holding a
    vocabulary value «letter» (significance-kinds' own word); never a guess from its text."""
    return bool((letters or {}).get(c["exhibit"])) or any(
        a.get("type") == "vocab" and c["values"].get(a["id"]) == "letter" for a in attrs)


def _echoes(c, phrases):
    """K439k (K439j D10): the criterion's own phrases its slice holds, folded as `find` folds a value."""
    text = _fold(c.get("slice") or "")
    return [p for p in phrases if re.search(r"(?<!\w)%s(?!\w)" % re.escape(_fold(p)), text)]


def _by_matter(rep, s, facts, attrs, maps, info, seen=None):
    """K440c5 (K440b D4): a companion bound to nothing (`per: matter`, MATTER) - each fact's values looked for in its
    slice, a «For» line named (it binds to no anchor); asked ONCE whatever the anchors hold: off the declared base
    routes it is not asked (`off_route`, K440c4), else an empty slot is one named line and one question."""
    named = rep["named"]
    info["matter"] = facts
    for c in facts:
        if c["for"]:
            named.append("%s (%s): its «For» names %s - «%s» binds to nothing (per: matter): re-bank it without --for"
                         % (c["id"], c["exhibit"], ", ".join(c["for"]), s["label"]))
        _look(c, attrs, c["exhibit"], named, maps)
    na = off_route(s, (seen or {}).get("routes")) if not facts else None
    if na:
        info["not_asked"] = {MATTER: ("route", na)}
    elif not facts:
        named.append("nothing is banked in «%s» yet (%s)" % (s["label"], command(rep["criterion"], s, rep["anchor"])))
        rep["questions"].append(s["question"])


def _by_fact(rep, s, anc, facts, attrs, maps, info, letters=None, filed=None, others=None, seen=None):
    """K439k3: `others` - the facts of the criterion's OTHER companions bound by fact (`report` reads them): the
    letters-only line says no document made apart from the petition is banked beside the letters, so it reads them
    too - measured on sample 08's copy once the count slot existed: a work whose records of use are letters and whose
    citation report is banked in the count slot read that line falsely. K439x2b (K439x2 E10): `seen` - the caller's
    reading (`criteria._slot_seen`); «money_differs» holds the pairs whose slices print amounts in no shared currency."""
    named = rep["named"]
    anchors = rep["anchors"]
    ids = {i["id"] for i in anchors}
    parts = "parts" in s["checks"]
    on_letter = "rests-on-letter" in s["checks"]
    echo = [p for p in s.get("echo") or () if isinstance(p, str) and p.strip()]
    for c in facts:
        for f in c["for"]:
            if f not in ids:
                named.append("%s (%s): its «For» names %s - not a banked %s of %s" % (c["id"], c["exhibit"], f,
                                                                                   anc["id"], rep["criterion"]))
        if not c["for"]:
            named.append("%s (%s): no «For» line - a %s binds to its %s by fact (--for F-n)" % (
                c["id"], c["exhibit"], s["id"], anc["id"]))
        # K439e: a part bound to a banked anchor has its needed values read with that anchor's other parts (below); a
        # part bound to none (an old per-name fact, a «For» naming no anchor) is still read alone
        _look(c, attrs, c["exhibit"], named, maps, need=not (parts and any(f in ids for f in c["for"])))
        if "compared" in s["checks"] and not c["values"].get("against"):
            # K439k3 (K439k2 D3): F.2(B)(1) [130] / M.4 [121] weigh citations relative to others' work in the field
            named.append("%s (%s): «%s» holds no comparison (against) - what the figure shows beside others' work in "
                         "the field, for the same years, is the attorney's reading" % (c["id"], c["exhibit"],
                                                                                     s["label"]))
        # K439c2 (K439c M2): the slot's `independent` check ran in `_by_name` only - a companion bound by fact (an
        # award's coverage, K439b D3) read a grantor's own page as coverage, silently
        rel = c["values"].get("relation")
        if "independent" in s["checks"] and rel and rel != "independent":
            # K439e2: the grantor's words name the anchor - a membership's review read «about its own award» (K439e)
            named.append("%s (%s): %s - not an independent source" % (c["id"], c["exhibit"],
                                                                      _says(rel, "source", anc["id"])))
        kind = (letters or {}).get(c["exhibit"]) if on_letter else None
        if kind:                        # K439e2 (K439d D5 c): an anchor's line (`_on_letter`) for a companion's fact
            named.append("%s (%s): sliced from %s, a support statement in the letters register (kind %s) - what it holds "
                         "in «%s»%s rests on its writer's word; whether the record holds the issuing body's own document "
                         "is the attorney's reading" % (c["id"], c["exhibit"], c["exhibit"], kind, s["label"],
                                                        " for %s" % ", ".join(c["for"]) if c["for"] else ""))
        if "before-filing" in s["checks"]:          # K439k (K439j D5): the companion's own date
            _after_filing(c, anc, filed, named, slot=s)
            _expiry_line(c, anc, filed, named, slot=s)  # K440l (K440k D2): a record whose validity ended before
        if "own-figures" in s["checks"]:            # K440x2 (K440w D5): figures from the person's own side
            _own_figures(c, named, own_docs(s))
        said = _echoes(c, echo) if echo and _is_letter(c, attrs, letters) else []
        if said:                                    # K439k (K439j D10): F.2(B)(3) «merely reiterate USCIS' definitions»
            # K439r (E-1648): the words name the anchor - «what it says others did with the work» was the contribution
            # criterion's, and a role's record took the same echo check
            named.append("%s (%s): a letter whose slice holds the criterion's own words (%s) - what it says of the %s, "
                         "beyond those words, is the attorney's reading"
                         % (c["id"], c["exhibit"], ", ".join("«%s»" % p for p in said), anc["id"]))
    need = [a["id"] for a in attrs if a.get("need")]
    day_attr = next((a for a in anc["attrs"] if a.get("type") == "date"), None)
    for i in anchors:
        mine = [c for c in facts if i["id"] in c["for"]]
        info["by_anchor"].append((i, mine))
        na = not_asked(s, i) if not mine else None
        if not mine and not na and off_route(s, (seen or {}).get("routes")):
            na = ("route", off_route(s, (seen or {}).get("routes")))       # K440c4 (K440c2 L2): the sections' route
        if na:                          # K439i (K439h D2): the anchor holds the invitation itself, or none is expected
            info.setdefault("not_asked", {})[i["id"]] = na
            continue
        if not mine and "provisional-date" in s["checks"]:
            # K440c7 (L3): a certificate is asked for a degree only where a provisional date is in play - the degree's
            # own attribute banked (its line, `_provisional_lines`, carries the command), or a job banked for it that
            # starts before its conferral date (the job's line, `_after_degree`, names the slot); else not asked: most
            # degrees have no provisional certificate, and an empty line per degree would ask for one that never was
            p = (rep.get("provisional") or {}).get(i["id"]) or {}
            if p.get("attr") or p.get("early"):
                rep["questions"].append(_ask(s, [i], anc))
            else:
                info.setdefault("not_asked", {})[i["id"]] = ("provisional", "")
            continue
        if not mine:
            named.append("%s (%s): nothing is banked in «%s» for it (--slot %s/%s --for %s)" % (
                i["id"], i["exhibit"], s["label"], rep["criterion"], s["id"], i["id"]))
            rep["questions"].append(_ask(s, [i], anc))
            continue
        if parts:                       # K439e: {needed attribute: the parts that hold it} - `section_lines` reads it
            pool = info.setdefault("pool", {})[i["id"]] = {a: [c["id"] for c in mine if c["values"].get(a)]
                                                           for a in need}
            miss = [a for a in need if not pool[a]]
            if miss:
                named.append("%s (%s): «%s» holds no %s in any of its facts (%s) - bank each from its copy, or record "
                             "why the copy prints none" % (i["id"], i["exhibit"], s["label"], " / ".join(miss),
                                                           ", ".join(c["id"] for c in mine)))
        if "in-force" in s["checks"]:
            _in_force(named, s, i, mine, day_attr)
        if "same-level" in s["checks"]:
            _same_level(named, s, anc, i, mine)
        if "same-measure" in s["checks"]:
            _same_measure(named, i, mine, (seen or {}).get("money_differs") or {})
        if "joins" in s["checks"]:                  # K440c2 (K440b D2)
            _joins(named, i, mine)
        if "after-degree" in s["checks"]:           # K440c2 (K440b D3); K440c7: the provisional date `_provisional` read
            _after_degree(named, s, i, mine, seen or {}, (rep.get("provisional") or {}).get(i["id"]))
        if "independent" in s["checks"] and not any(c["values"].get("relation") == "independent" for c in mine):
            named.append("%s (%s): «%s» holds %s for it, none from an independent source" % (
                i["id"], i["exhibit"], s["label"], ", ".join(c["id"] for c in mine)))
        if "gains" in s["checks"]:                  # K440x2 (K440w D4)
            _gains_line(named, s, i, mine)
        apart = [o for o in others or () if i["id"] in o["for"] and not _is_letter(o, (), letters)]
        if "letters-only" in s["checks"] and not apart and all(_is_letter(c, attrs, letters) for c in mine):
            # K439k (K439j D10): AAO MAR262026_02B2203 p.7 - solicited letters, preexisting independent evidence.
            # K439k3: `apart` - a fact of another companion bound to this anchor that is not a registered statement
            # (a count's report) is a document made apart from the petition; the line is silent beside one
            named.append("%s (%s): every record banked for it in «%s» is a letter (%s) - no document made apart from "
                         "the petition is banked beside them; what they show is the attorney's reading" % (
                             i["id"], i["exhibit"], s["label"], ", ".join(c["id"] for c in mine)))


def _in_force(named, s, i, mine, day_attr):
    """K439e2 (K439d D5 d): the periods a companion's facts hold for one anchor, set beside the anchor's first date (a
    membership's «since»): a period that does not hold that day, or holds only part of it, is named, and so is an
    anchor none of whose facts holds a period. Every part's period is read - measured: the title page held the edition
    and a history page its period, two facts of one membership. What applied is the attorney's reading, never krokai's."""
    did = day_attr["id"] if day_attr else "date"
    v = i["values"].get(did) or ""
    day = _one(v)
    when = "%s's %s %s" % (i["id"], did, v) if v else "%s's %s (not banked)" % (i["id"], did)
    held = [(c, c["values"]["period"]) for c in mine if c["values"].get("period")]
    if not held:
        named.append("%s (%s): no fact of «%s» holds a period (%s) - whether that edition was in force on %s is not "
                     "shown; bank the period its document or an archived copy prints (--set \"period=%s\")"
                     % (i["id"], i["exhibit"], s["label"], ", ".join(c["id"] for c in mine), when,
                        _hint({"type": "period"})))
        return
    for c, p in held:
        sp = span(p)
        if sp is None:                  # `facts add` refuses one; an older or hand-edited bank can still hold it
            named.append("%s (%s): its period «%s» is not a span krokai reads (2016, 2016-09, 2015-2017, "
                         "2016-01..2016-06) - nothing is set beside %s" % (c["id"], c["exhibit"], p, when))
        elif not day or (sp[0] <= day[0] and day[1] <= sp[1]):
            continue
        elif day[1] < sp[0] or sp[1] < day[0]:
            named.append("%s (%s): its period %s does not include %s - another edition than the one in force then? "
                         "which edition applied is the attorney's reading" % (c["id"], c["exhibit"], p, when))
        else:
            named.append("%s (%s): its period %s holds only part of %s - which edition applied on the day is for the "
                         "record to show" % (c["id"], c["exhibit"], p, when))


def _joins(named, i, mine):
    """K440c2 (K440b D2): each evaluation banked for one degree - one that says it joins several credentials, or
    education and experience, into one degree is named with the chapters that read such a joining (6 USCIS-PM F.5(A)(2)
    on foreign equivalent degrees; E.9: an evaluation is advisory, the final determination is the officer's); the U.S.
    degree it names is printed beside the programme's length as the degree's own record prints it (an evaluation may
    restate a length - the school's record is the one set beside it). Never whether the equivalence holds."""
    ln = i["values"].get("length") or ""
    for c in mine:
        j, eq = c["values"].get("joins") or "", c["values"].get("equates") or ""
        if j in JOINS_WORDS:
            named.append("%s (%s): the evaluation joins %s into one degree (joins %s) - read 6 USCIS-PM F.5(A)(2) and E.9 "
                         "beside it: what the evaluation rests on, and the weight it carries, is the attorney's reading"
                         % (c["id"], c["exhibit"], JOINS_WORDS[j], j))
        if eq:
            named.append("%s (%s): equates «%s» - %s's length as its own record prints it: %s" % (
                c["id"], c["exhibit"], eq, i["id"], "«%s»" % ln if ln else
                "not banked (--set \"length=<as the school prints it>\" on %s, from its copy)" % i["id"]))


def _after_degree(named, s, i, mine, seen, p=None):
    """K440c7 (L3): `p` - `_provisional`'s entry for the degree: the provisional date read is its certificate's where one
    is banked (the line names that fact), else the degree's own attribute; a job before the conferral with no
    provisional date at all names the certificate's slot (none off its routes).
    K440c2 (K440b D3): the jobs banked for one degree, from their dates and folders only - a period whose first day
    is before the degree's conferral date (with a provisional date banked on or before that first day: 6 USCIS-PM F.5
    footnote 8 - the provisional date counts toward post-baccalaureate experience only where every substantive
    requirement is shown complete by then, Matter of O-A-, Inc., Adopted Decision 2017-03), a job whose fact is sliced
    from the client's own statement (`layers`: the layer folder of its file, `criteria._slot_seen`), a job with no
    schedule or no duties banked, two jobs whose periods overlap. Never a sum of years, never a word on progression or
    the specialty, never a gap between jobs - those are the attorney's reading of the letters."""
    cv = i["values"].get(DEGREE_DATES[0]) or ""
    pv = (p["date"] if p else i["values"].get("provisional")) or ""
    conf, prov = _one(cv), _one(pv)
    pw = pv + _by_words(p)
    hint = ("; a provisional certificate's or results notice's date, if one was issued: --slot %s/%s --for %s (6 "
            "USCIS-PM F.5 footnote 8)" % (p["crit"], p["slot"]["id"], i["id"]) if p and not p["off"] else "")
    layers = seen.get("layers") or {}
    if seen.get("layers_error") and mine:
        named.append("%s (%s): the folders of its jobs' files could not be read (%s) - whether one rests on the client's "
                     "own statement is not shown here" % (i["id"], i["exhibit"], seen["layers_error"]))
    held = []
    for c in mine:
        per = c["values"].get("period") or ""          # K440c7: «per», not «p» - p is the provisional entry now
        sp = span(per) if per else None
        if sp:
            held.append((sp, c))
        if sp and conf and sp[0] < conf[0]:
            if prov and prov[1] <= sp[0]:
                named.append("%s (%s): its period %s starts before %s's conferral date %s and after its provisional date "
                             "%s - 6 USCIS-PM F.5 footnote 8: whether every substantive requirement of the degree was "
                             "complete by the provisional date is a case-specific analysis; the provisional date counts "
                             "toward post-baccalaureate experience only where that is shown (Matter of O-A-, Inc., "
                             "Adopted Decision 2017-03)" % (c["id"], c["exhibit"], per, i["id"], cv, pw))
            else:
                named.append("%s (%s): its period %s starts before %s's conferral date %s%s - the experience counted "
                             "is the experience after the degree (6 USCIS-PM F.5(D)(1)); which months count is the "
                             "attorney's reading%s" % (c["id"], c["exhibit"], per, i["id"], cv,
                                                       " and before its provisional date %s" % pw if prov else "",
                                                       "" if prov else hint))
        _job_reads(named, c, s["label"], layers, "8 C.F.R. § 204.5(k)(3)(i)(B)")
    _overlaps(named, held)


# K440i (K440h D1): the words a job's missing schedule reads with - the base's after its degree (byte-identical since
# K440c2: the selftest pins them), the ten-years anchor's with its own address (E-1648) and its time basis
NO_SCHEDULE = "no schedule (whether the letter says full-time)"
NO_SCHEDULE_TEN = ("no schedule or time-basis (whether the letter says full-time: 8 C.F.R. § 204.5(k)(3)(ii)(B) speaks "
                   "of full-time experience)")
NO_DUTIES = "no duties (8 C.F.R. § 204.5(g)(1) asks the letter to describe them)"


def _job_reads(named, c, label, layers, address, schedule=NO_SCHEDULE, sched=("schedule",)):
    """K440i (K440h D1): one job's own lines, factored out of `_after_degree` for the ten-years anchor - its fact sliced
    from the client's own statement (`layers`: the layer folder of its file) beside the address that asks letters from
    employers, and no schedule (none of the keys `sched` banked) or no duties banked."""
    if layers.get(c["id"]) == "client-statements":
        named.append("%s (%s): rests on the client's own statement (exhibits/client-statements/) - %s asks letters from "
                     "current or former employers for these years" % (c["id"], c["exhibit"], address))
    miss = [w for keys, w in ((sched, schedule), (("duties",), NO_DUTIES)) if not any(c["values"].get(k) for k in keys)]
    if miss:
        named.append("%s (%s): %s banked in «%s» - bank each as the letter prints it, or record that it prints none"
                     % (c["id"], c["exhibit"], " and ".join(miss), label))


def _overlaps(named, held):
    """K440i: `[(span, fact)]` of jobs - each two whose periods overlap, one line (factored out of `_after_degree`)."""
    held.sort(key=lambda x: (x[0][0], x[1]["id"]))
    for n, (a, ca) in enumerate(held):
        for b, cb in held[n + 1:]:
            if b[0] <= a[1]:
                named.append("%s and %s: their periods overlap (%s, %s) - two jobs at once, or one job banked twice: "
                             "read both" % (ca["id"], cb["id"], ca["values"]["period"], cb["values"]["period"]))


def _job_anchor_lines(named, anc, anchors, seen):
    """K440i (K440h D1, D2, D6): the ten-years anchor's jobs (check «jobs») - the base job's lines without its degree
    (`_job_reads`, `_overlaps`; the received day's line is `_after_filing`'s), a schedule banked with no time basis
    (the person sets full-time or part-time as the letter prints it; krokai reads no words of the schedule), and each
    job's letter beside the letters register (`seen["register"]`, read by `criteria._slot_seen`): a letter with no
    register line names 8 C.F.R. § 204.5(g)(1)'s writer and the command that records it, a letter registered under
    another kind names that kind. Never a sum of years, a length, a fraction or a gap - the attorney's reading."""
    layers = seen.get("layers") or {}
    if seen.get("layers_error") and anchors:
        named.append("the folders of the jobs' files could not be read (%s) - whether one rests on the client's own "
                     "statement is not shown here" % seen["layers_error"])
    held = []
    for d in anchors:
        per = d["values"].get("period") or ""
        sp = span(per) if per else None
        if sp:
            held.append((sp, d))
        _job_reads(named, d, anc["label"], layers, "8 C.F.R. § 204.5(k)(3)(ii)(B)", NO_SCHEDULE_TEN,
                   ("schedule", "time-basis"))
        if d["values"].get("schedule") and not d["values"].get("time-basis"):
            named.append("%s (%s): its schedule «%s» is banked with no time-basis - set full-time or part-time as the "
                         "letter prints it (--set time-basis=full-time or part-time, when the fact is banked again)"
                         % (d["id"], d["exhibit"], d["values"]["schedule"]))
    _overlaps(named, held)
    reg = seen.get("register") or {}
    if reg.get("error"):
        if anchors:
            named.append("the letters register could not be read (%s) - who wrote each job's letter is not shown here"
                         % reg["error"])
        return
    exs = {}
    for d in anchors:
        if d["exhibit"] not in ("", "?") and layers.get(d["id"]) != "client-statements":
            exs.setdefault(d["exhibit"], []).append(d["id"])
    for ex, fids in exs.items():
        kind = (reg.get("kinds") or {}).get(ex)
        if ex in (reg.get("excluded") or ()):
            named.append("%s (%s): its letter is excluded from the letters register - who wrote it (8 C.F.R. § "
                         "204.5(g)(1): the writer's name, address and title) is recorded nowhere krokai reads; "
                         "`krokai letters %s` shows why" % (", ".join(fids), ex, ex))
        elif not kind:
            # the kind stays the person's: a letter from a customer or a colleague copied in as employer-letter would hide
            # the line below (an agent runs a printed command as it stands - the K316 field study)
            named.append("%s (%s): no letters-register line - 8 C.F.R. § 204.5(g)(1): the letter includes its writer's "
                         "name, address and title; record who wrote it and what it is (kind employer-letter for the "
                         "employer's own letter): `krokai letters add %s --kind <kind> --name-from \"<the name as "
                         "printed>\" --position-from \"<the title as printed>\" --date-from \"<the date as printed>\" "
                         "--by <who>`" % (", ".join(fids), ex, ex))
        elif kind != "employer-letter":
            named.append("%s (%s): registered in the letters register as kind «%s», not employer-letter - 8 C.F.R. § "
                         "204.5(k)(3)(ii)(B) names letters from current or former employers: who wrote it is the "
                         "attorney's reading" % (", ".join(fids), ex, kind))


TWO_QUESTIONS = ("the job after the degree (8 C.F.R. § 204.5(k)(3)(i)(B): progressive post-baccalaureate experience in "
                 "the specialty) and the ten years (8 C.F.R. § 204.5(k)(3)(ii)(B): full-time experience in the "
                 "occupation)")


def _two_questions(named, cat, crit_id, slot_id, other_check, bank):
    """K440i2 (K440h D4): a job's letter read for two questions - the base's job after the degree (a slot with the
    check after-degree) and the ten years (an anchor with the check jobs). One fact banked in both slots (the comma
    list), or two facts of one exhibit whose slices nest (spacing and case aside), one in each slot: one 🟡 line in
    BOTH statuses naming the two questions, values only - each question stays its own, and which months count for
    each is the attorney's reading. `one-document` stays anchor-only (base/position is a companion); silent when no
    fact is read twice, so a matter without one prints what it printed before."""
    here = (crit_id, slot_id)
    order = [h for h, _c in holders(cat)]                # the base first - the comma list's order
    there = [(h, s["id"]) for h in order if h != crit_id for s in slots_of(cat, h) if other_check in s["checks"]]
    if not there or not bank:
        return
    for fid in sorted(bank):
        e = bank[fid] or {}
        pl = placements(e, cat)
        if here not in pl:
            continue
        both = [t for t in there if t in pl]
        if both:
            named.append("%s (%s) is read for two questions - banked as %s: %s - each question stays its own; which "
                         "months count for each is the attorney's reading" % (
                             fid, e.get("exhibit") or "?", " and ".join("%s/%s" % p for p in sorted(
                                 [here] + both, key=lambda p: order.index(p[0]))), TWO_QUESTIONS))
            continue
        mine = " ".join((e.get("slice") or "").split()).casefold()
        for gid in sorted(bank):
            g = bank[gid] or {}
            if gid == fid or (g.get("exhibit") or "?") != (e.get("exhibit") or "?"):
                continue
            gpl = placements(g, cat)
            hit = [t for t in there if t in gpl and here not in gpl]
            theirs = " ".join((g.get("slice") or "").split()).casefold()
            if not hit or not mine or not theirs or (mine not in theirs and theirs not in mine):
                continue
            pair = sorted([here, hit[0]], key=lambda p: order.index(p[0]))
            named.append("%s (%s) and %s (%s): one slice of one exhibit banked twice - as %s/%s here and as %s/%s: read "
                         "for two questions, %s; one fact holds both slots: --slot %s - each question stays its own"
                         % (fid, e.get("exhibit") or "?", gid, g.get("exhibit") or "?", here[0], here[1], hit[0][0],
                            hit[0][1], TWO_QUESTIONS, ",".join("%s/%s" % p for p in pair)))


def _two_criteria(named, cat, crit_id, slot_id, other_check, bank):
    """K440l2 (K440k D7): one document offered for two criteria - a license or certification (an anchor with the check
    two-criteria) and an academic record or the base's degree (an anchor with the check one-document). One fact banked
    in both slots (the comma list), or two facts of one exhibit whose slices nest (spacing and case aside), one in each:
    one 🟡 line in BOTH statuses naming the two by the category's own names and addresses - each asks its own evidence,
    and what the document is under each is the attorney's reading. Never `one-document`'s comma-list advice: one fact
    holding a diploma as a license is the case itself (K440k's sample m4, F-009). The pattern is `_two_questions`'
    (K440i2). Measured on K440k's sample m2 at 37ea424: a diploma banked as an academic record (F-001) and as a license
    (F-002) read with no line in either status; SEP112026_01B5203 p.3 and MAY092022_02B5203 p.3 read diplomas under (A)
    and certificates under (C) apart. Silent when no fact is offered twice."""
    here = (crit_id, slot_id)
    order = [h for h, _c in holders(cat)]                # the base first - the comma list's order
    there = [(h, s["id"]) for h in order if h != crit_id for s in slots_of(cat, h)
             if s["kind"] == "anchor" and other_check in s["checks"]]
    if not there or not bank:
        return

    def words(pair):
        return " and ".join("%s (%s)" % ((_crit(cat, h) or {}).get("label") or h, (_crit(cat, h) or {}).get("address")
                                         or h) for h, _s in pair)
    end = "each asks its own evidence; what the document is under each is the attorney's reading"
    for fid in sorted(bank):
        e = bank[fid] or {}
        pl = placements(e, cat)
        if here not in pl:
            continue
        both = [t for t in there if t in pl]
        if both:
            pair = sorted([here] + both, key=lambda p: order.index(p[0]))
            named.append("%s (%s) is banked as %s: one document offered for %s - %s" % (
                fid, e.get("exhibit") or "?", " and ".join("%s/%s" % p for p in pair), words(pair), end))
            continue
        mine = " ".join((e.get("slice") or "").split()).casefold()
        for gid in sorted(bank):
            g = bank[gid] or {}
            if gid == fid or (g.get("exhibit") or "?") != (e.get("exhibit") or "?"):
                continue
            gpl = placements(g, cat)
            hit = [t for t in there if t in gpl and here not in gpl]
            theirs = " ".join((g.get("slice") or "").split()).casefold()
            if not hit or not mine or not theirs or (mine not in theirs and theirs not in mine):
                continue
            pair = sorted([here, hit[0]], key=lambda p: order.index(p[0]))
            named.append("%s (%s) and %s (%s): one slice of one exhibit banked as %s/%s here and as %s/%s there: one "
                         "document offered for %s - %s" % (fid, e.get("exhibit") or "?", gid, g.get("exhibit") or "?",
                                                           here[0], here[1], hit[0][0], hit[0][1], words(pair), end))


def _same_level(named, s, anc, i, mine):
    """K439e2 (K439d D5 e): each companion fact's level beside its anchor's, read after case and spaces (`_fold`):
    a level printed otherwise is named with both texts - «fellow» beside «Fellow» is not; nothing when either holds
    none (an empty needed value is named elsewhere)."""
    lv = i["values"].get("level")
    if not lv:
        return
    for c in mine:
        cl = c["values"].get("level")
        if cl and _fold(cl) != _fold(lv):
            named.append("%s (%s): the level «%s» - not «%s», the level of %s (the %s it binds to): %s of another "
                         "level? which level they are for is the attorney's reading"
                         % (c["id"], c["exhibit"], cl, lv, i["id"], anc["id"], s["id"]))


def _same_measure(named, i, mine, money):
    """K439x2b (K439w D6 / D11, K439x2 E10): each comparison fact banked for the anchor fact `i`, set beside it - one 🟡
    line listing what differs or is not stated: the measure (values), the period (as printed; spans compared only to
    say they differ), the territory (folded words - «domestic» and «North America» are never equated) and the currency
    (`money`, read from both slices by the caller, as printed, never converted). Silent when all four agree; never
    which figure is larger and never the exit code."""
    iv = i["values"]
    for c in mine:
        cv, bits = c["values"], []
        for k in ("measure", "period", "territory"):
            a, b = (iv.get(k) or "").strip(), (cv.get(k) or "").strip()
            if not a or not b:
                bits.append("%s %s beside %s" % (k, "«%s»" % b if b else "not stated", "«%s»" % a if a else "not stated"))
                continue
            sa, sb = (span(a), span(b)) if k == "period" else (None, None)
            same = sa == sb if sa and sb else _fold(a) == _fold(b)
            if not same:
                bits.append("%s «%s» beside «%s»" % (k, b, a))
        cur = money.get((c["id"], i["id"]))
        if cur:
            bits.append("amounts %s beside %s - no currency the two share, as printed" % (
                ", ".join("«%s»" % x for x in cur[1]), ", ".join("«%s»" % x for x in cur[0])))
        if bits:
            named.append("%s (%s) beside %s (%s): %s - what differs or is not stated, never which figure is larger; "
                         "whether they compare is the attorney's reading" % (c["id"], c["exhibit"], i["id"], i["exhibit"],
                                                                             "; ".join(bits)))


def _says(rel, noun, anchor="award"):
    # K439e2: the words name the anchor - «about its own award» was printed for a membership's judges (K439e); the
    # vocabulary's wording carries the place, so no line here branches on a value (k377 grep: «grantor» is a slot id too)
    w = {"outlet": "the %s's own statement about itself" % noun}.get(rel) or RELATION_SAYS.get(rel, rel)
    return w.replace("{anchor}", anchor or "award")


def _shown(d, attrs, b=None, pool=None):
    bits = []
    for a in attrs:
        v = d["values"].get(a["id"])
        if a.get("type") == "lang":
            if v:
                bits.append("language %s" % v)
            continue
        if v:
            bits.append(("%s %s" % (a.get("noun") or a["id"], v)) if a["type"] != "text" or a.get("noun")
                        else "%s «%s»" % (a["id"], v))
        elif a.get("need"):
            held = (pool or {}).get(a["id"])          # K439e: another part of the same anchor holds it («parts»)
            bits.append("%s in %s" % (a["id"], ", ".join(held)) if held else "%s not banked" % a["id"])
    if d.get("translation"):
        bits.append(d["translation"])
    return " · ".join(bits)


def _kind_words(s, anc):
    if s["kind"] == "anchor":
        return "anchor"
    b = bind_of(s, anc)
    if b:
        return "companion, one dossier per %s" % (b.get("noun") or b["id"])
    if s.get("per") == MATTER:                      # K440c5: bound to nothing
        return "companion, once in the matter - bound to no %s" % anc["id"]
    return "companion of each %s, bound by --for" % anc["id"]


def _decides(s):
    return "; ".join(["%s - %s" % (w, who) for w, who in s["decides"]] + [TOOL_LINE])


def _route_words(s, declared):
    """K440c4 (K440c2 L2): why a slot is not asked on the routes the sections declare - their ids, the slot's own."""
    return "the base route%s declared: %s - «%s» is asked on %s" % (
        "s" if len(declared) > 1 else "", ", ".join(declared), s["label"],
        ", ".join(r for r in s.get("routes") or () if isinstance(r, str)))


def section_lines(rep, notes=None, tail=()):
    """The console lines of `petition status <criterion>` for a criterion with slots: presence first and last. K380e3:
    `notes` ({exhibit id: words}) ends the line of each fact sliced from that exhibit - the letters register's note,
    computed by the caller (`criteria._letter_notes`: this layer never reads the register); `tail`, the caller's lines
    after the slots."""
    if not rep.get("slots") or not rep.get("anchor"):
        return []
    crit, anc = rep["criterion"], rep["anchor"]

    def nb(d):
        w = (notes or {}).get(d["exhibit"])
        return " · %s" % w if w else ""
    out = ["", "   evidence slots (krokai's category data: addresses only - the law's words come from your bank)",
           "   %s" % PRESENCE]
    for s in rep["slots"]:
        out.append("   ▸ %s (%s) - %s · %s · who gathers it: %s" % (s["id"], _kind_words(s, anc), s["label"], s["pm"],
                                                                 s["gatherer"]))
        if s["kind"] == "anchor":
            for d in rep["anchors"]:
                out.append("       %s %s · %s%s" % (d["id"], d["exhibit"], _shown(d, s["attrs"]), nb(d)))
            if not rep["anchors"] and rep.get("off_route"):         # K440c4 (K440c2 L2): its reason, never empty
                out.append("       not asked: %s" % _route_words(s, rep["off_route"]))
            elif not rep["anchors"]:
                out.append("       empty - bank one: %s" % command(crit, s, anc))
        else:
            info = rep["companions"].get(s["id"]) or {}
            attrs = attrs_of(s, anc)
            if info.get("bind"):
                b = info["bind"]
                for g in info["groups"]:
                    out.append("       %s - %d %s(s): %s" % (g["label"], len(g["anchors"]), anc["id"], ", ".join(
                        "%s %s" % (i["id"], _dated(anc, i["values"])) for i in g["anchors"])))
                    for c in g["facts"]:
                        out.append("         %s %s · %s%s" % (c["id"], c["exhibit"], _shown(c, [a for a in attrs
                                                                                             if a is not b]), nb(c)))
                    if not g["facts"] and g.get("not_asked"):   # K439m (K439l2 D6): no line, no question - its reason
                        out.append("         not asked: %s" % ", ".join("%s's %s is «%s»" % (fid, na[0], na[1])
                                                                     for fid, na in info["not_asked"][g["label"]]))
                    elif not g["facts"]:
                        out.append("         empty - bank one: %s" % command(crit, s, anc).replace(
                            _hint(b, s, anc), g["label"], 1))
                if not info["groups"]:      # K439c2 (K439c M9): «names a association» - the article follows the noun
                    nn = b.get("noun") or b["id"]
                    out.append("       empty - no banked %s names %s %s yet" % (anc["id"], "an" if nn[:1] in "aeiou"
                                                                             else "a", nn))
                for o, near in info["orphans"]:
                    out.append("       %s - %s facts banked, but no %s of this criterion names it%s" % (
                        o, s["id"], anc["id"], " (a misspelt name? closest: %s)" % near if near else ""))
            elif s.get("per") == MATTER:                    # K440c5 (K440b D4): bound to nothing, once in the matter
                for c in info.get("matter") or ():
                    out.append("       %s %s · %s%s" % (c["id"], c["exhibit"], _shown(c, attrs), nb(c)))
                na = (info.get("not_asked") or {}).get(MATTER)
                if not info.get("matter") and na:
                    out.append("       not asked: %s" % _route_words(s, na[1]))
                elif not info.get("matter"):
                    out.append("       empty - bank one: %s" % command(crit, s, anc))
            else:
                for i, mine in info.get("by_anchor") or ():
                    if mine:
                        pool = (info.get("pool") or {}).get(i["id"])
                        for c in mine:
                            out.append("       %s ← %s %s · %s%s" % (i["id"], c["id"], c["exhibit"],
                                                                    _shown(c, attrs, pool=pool), nb(c)))
                    elif (info.get("not_asked") or {}).get(i["id"], ("",))[0] == "route":    # K440c4 (K440c2 L2)
                        out.append("       %s - not asked: %s" % (i["id"], _route_words(s, info["not_asked"][i["id"]][1])))
                    elif (info.get("not_asked") or {}).get(i["id"], ("",))[0] == "provisional":    # K440c7 (L3)
                        out.append("       %s - not asked: no provisional date is banked for it and no job banked for "
                                   "it starts before its conferral date - if a certificate was issued: %s"
                                   % (i["id"], command(crit, s, anc, i["id"], optional=False)))
                    elif (info.get("not_asked") or {}).get(i["id"]):     # K439i: no line, no question - its reason
                        out.append("       %s - not asked: its %s is «%s»" % ((i["id"],) + info["not_asked"][i["id"]]))
                    else:
                        out.append("       %s - empty - bank one: %s" % (i["id"], command(crit, s, anc, i["id"])))
                if not info.get("by_anchor") and rep.get("off_route") and off_route(s, rep["off_route"]):
                    out.append("       not asked: %s" % _route_words(s, rep["off_route"]))    # K440c4 (K440c2 L2)
                elif not info.get("by_anchor"):
                    out.append("       empty - it binds to a banked %s (--for its F-number)" % anc["id"])
        out.append("     decides: %s" % _decides(s))
    out += ["   %s" % t for t in tail]
    if rep["named"]:
        out.append("   named - to read before filing (krokai lists; it never weighs the evidence):")
        out += ["     🟡 %s" % n for n in rep["named"]]
    if rep.get("searched"):                    # K439g2 (K439f D6): a lead, or its absence, reads against its search
        out.append("   leads - what krokai searched: %s" % "; ".join(rep["searched"]))
    if rep["questions"]:
        out.append("   questions for the client (krokai's words; an answer is a lead - bank the copy it points to):")
        out += ["     ? %s" % q for q in rep["questions"]]
    out.append("   %s" % PRESENCE)
    return out


def miss_items(rep, cap=6):
    """The overview's «before filing» lines for an argued criterion with slots - 🟡 only, never a gate."""
    i = rep["criterion"]
    lines = [("🟡", "%s: %s" % (i, n)) for n in rep["named"]]
    if len(lines) > cap:
        lines = lines[:cap] + [("🟡", "%s: %d more - krokai petition status %s" % (i, len(lines) - cap, i))]
    return lines


def banked_for(bank, crit_id):
    """The fact ids whose «Criterion» names `crit_id` (one fact may serve several criteria)."""
    return sorted(f for f, e in (bank or {}).items() if crit_id in criteria_of((e or {}).get("criterion")))


def protocol_lines(cat, crit_id):
    """`agents --petition <category> --criterion <id>`: the criterion's slots - the ready command of each FIRST (an
    agent's tool shows the first ~2 000 characters of an output, ledger E-1574; K377 C8 measured them at character
    5 468 of 7 563), then what each holds, who gathers it, who decides what. Never the law's words, never whether the
    criterion is satisfied."""
    slots = slots_of(cat, crit_id)
    anc = anchor_of(slots)
    if not slots or anc is None:
        return []
    out = ["Evidence slots for %s - %s (krokai's category data - what the criterion needs; the law's words come from "
           "your bank). One fact = one short slice: the sentence its values stand in."
           % (crit_id, BASE_LABEL if crit_id == BASE else (_crit(cat, crit_id) or {}).get("label") or crit_id)]
    for s in slots:
        out.append("- %s (%s): %s · %s" % (s["id"], _kind_words(s, anc), s["label"], s["pm"]))
        out.append("  %s" % command(crit_id, s, anc, optional=False))
    # K439e: each slot's optional values after EVERY command - with them between the commands, the membership
    # criterion's fourth slot (the association's profile) stood at character 2 047 (selftest k377 agents)
    opts = [(s["id"], optional_sets(s, anc)) for s in slots if optional_sets(s, anc)]
    if opts:
        out.append("Optional values of each slot (add them to its command):")
        out += ["- %s: %s" % (sid, " ".join(o)) for sid, o in opts]
    out.append("What each slot holds, who gathers it, who decides:")
    for s in slots:
        out.append("- %s: %s · who gathers it: %s" % (s["id"], s["fact"], s["gatherer"]))
        out.append("  decides: %s" % _decides(s))
        out.append("  ask the client: %s" % _PLACE_RX.sub(lambda m: "<its %s's %s>" % (anc["id"], m.group(1)) if m.group(
            1) != "dates" else "<its %ss' dates>" % anc["id"], s["question"]))
    out.append("- `krokai petition status %s` lists what holds each slot, what is empty and what is named - %s."
               % (crit_id, PRESENCE))
    return out
