---
name: krokai-exhibit-labels
description: Use when asked to label, stamp, mark, Bates-number or page-number PDF files, or to add a header, a footer or an exhibit name ("Exhibit A-1") to the pages of evidence - and when capturing a web page as an exhibit. Run `krokai labels add`, which writes labelled COPIES and proves every page unchanged; never write your own PDF stamping script and never edit an exhibit in place.
---

# Exhibit labels on PDF pages - the krokai way

Measured on a real petition package: an agent asked to put the exhibit name on every page wrote its
own stamping scripts and ran them several times over the same files. Each pass painted a white band
over the previous label and over the browser's printed date and address. The text stayed in the
file, so a reader of the text saw words the officer could not see, and the pages lost their capture
date and address. Web pages captured as screenshots held no text but the label.

1. **Label with the command, never with your own code** (PyMuPDF, pypdf, Ghostscript, an image
   editor - none of them). If `krokai` or its PDF engine (`krokai[pdf]`) is missing, say so and
   stop - do not write a stamping script instead.

   ```
   krokai labels add "<original.pdf>" --text "Exhibit A-1" --out "<new folder>"
   krokai labels add "<original.pdf>" --text "Exhibit A-1" --first-page --out "<new folder>"
   krokai labels add --map labels.tsv --out "<new folder>"     # one row per file: file, a TAB, the label
   ```

   The copy is the original's bytes plus one appended revision holding only the label's text, in an
   empty light margin (bottom right by default; `--where`). Every page is checked against the
   original and the copy is deleted if anything else changed. `--out` must be a NEW folder; it gets
   `krokai-labels.json` with both SHA-256 hashes. The label is plain ASCII («Exhibit A-1, page {page}
   of {pages}»); `{page}` counts pages inside ONE file - there is no running Bates number across
   files: give each file its own label with `--map`, and if the person needs true Bates numbers, say
   that krokai does not make them.

2. **Label the original, once.** USCIS suggests the bottom of the FIRST page of each exhibit
   (`--first-page`). Never label a labelled file, never cover an old label, a date, an address or a
   page number with a white box - covered text is still in the file and reads as evidence text nobody
   can see. To redo a label, delete the labelled copy in the `--out` folder (never an original) and
   label the original again.

3. **A refusal is the answer.** No free margin, an existing label, an encrypted, digitally signed or
   damaged PDF, layers hidden by default, a non-ASCII label - read the reason and tell the person;
   any refusal makes the command exit 1. Do not remove a password, a signature or a layer yourself:
   ask the person for an unprotected or printed copy. `--over-existing-label` only when the person
   says in so many words that the old stamp belongs to the document itself.

4. **Web pages: print to PDF, do not screenshot.** Printing is capture, not stamping. Chrome's Print
   -> Save as PDF with «Headers and footers» and «Background graphics» on keeps the text, the address
   and the date; Playwright: `page.pdf(path=..., display_header_footer=True, print_background=True,
   margin={"top": "0.5in", "bottom": "0.5in"})` - margins are 0 by default and the header needs them.
   A screenshot may go BESIDE the PDF, never instead of it. Then label the PDF with step 1.

5. **Check a package someone else labelled:** `krokai labels audit "<folder>"` names text hidden
   under white bands at the page edges, pages labelled more than once and pages with no text but
   the label; a krokai-labelled file is re-proved against its own original bytes and read the same
   way. 🔴 lines exit 1; 🟡 lines are findings too - report them.

USCIS: «You may also label the evidence at the bottom of the first page of each piece of evidence»
(Form I-140 filing procedures); online uploads: PDF, at most 12 MB, not encrypted or
password-protected (Tips for Filing Forms Online). `krokai labels --help` has every option.
