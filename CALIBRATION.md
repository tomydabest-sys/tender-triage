# Calibration record

How the matching thresholds were set, and why the first version's numbers were
not trustworthy. Kept because the headline figure is only meaningful if the way
it was measured is visible.

## Method

All 35 requirements in the sample ITT were read by hand against the 18-answer
library and labelled REUSE / PARTIAL / GAP before the scoring was tuned
(`gold_labels.json`). The labels were not edited afterwards.

The thresholds, however, were chosen using those same labels. Every figure in
parts 1 and 3 that comes from `evaluate.py` is therefore in-sample: it says how
well the thresholds fit these 35 requirements, not how they would do on the next
tender. Part 3 adds a leave-one-out estimate to put a number on that difference.

`evaluate.py` scores the tool output against those labels. The metric that
matters is **precision on REUSE**: of the answers the tool tells the bid team to
reuse, how many genuinely are. A false REUSE is the expensive failure — it means
an unanswered requirement ships inside a submission nobody re-checked. A false
GAP only costs someone reading a question they didn't need to.

## Version 1 — rejected

Raw IDF-weighted token overlap, thresholds 0.42 / 0.22.

| | |
|---|---|
| Reported reusable | 26 of 35 (74%) |
| Actually reusable | 19 of those 26 |
| **REUSE precision** | **73%** |
| Real gaps called REUSE | 7 |

The 74% headline was wrong, and wrong in the dangerous direction. Three examples
of what it was doing:

- **5.1 Social value** (10% weighting, the single largest question in the ITT) was
  matched to the *UK service desk* answer. Both texts contain "deliver",
  "contract" and "customer".
- **6.4 Acceptance of contract terms** was matched to the *staff vetting* answer.
- **1.6 Modern Slavery Act statement** was matched to the *ISO 27001* answer, on
  the shared word "compliance".

The cause was the IDF form. `n / (1 + df)` still gives weight near 1 to a word
appearing in most answers, so a match could be carried entirely by bid
boilerplate. With short questions there was little else to outvote it.

## Version 2 — superseded by part 3

Three changes:

1. **Log IDF.** `log(n / (1 + df))` drives common vocabulary to zero weight
   instead of near one.
2. **Distinctive-token floor.** A match must share at least two tokens that
   appear in no more than a third of the library (one token for PARTIAL). A high
   overlap ratio built only from boilerplate no longer qualifies.
3. **Subject-area gate.** Every stored answer is classified with the same routing
   rules as the requirements. A cross-area match is penalised by 55%, so a
   security answer cannot win a sustainability question on wording alone.

An intermediate attempt used the *median* IDF as the distinctive-token cutoff.
That was too strict — it admitted only words appearing in exactly one answer, and
threw out the genuine Windows 11 (2.2) and data erasure (4.3) matches as gaps.
Precision was perfect and recall collapsed to 48%. The third-of-library cutoff
recovered those without readmitting any false matches.

## Result

| | v1 | v2 |
|---|---|---|
| REUSE precision | 73% | **95%** |
| REUSE recall | 95% | **95%** |
| Correct source answer identified | — | **100%** (19/19) |
| Real gaps wrongly called REUSE | 7 | **0** |

The one remaining false REUSE is 2.6, where the tool proposes the catalogue
answer for lifecycle refresh scheduling. Manual review called that partial rather
than full coverage. It is a disagreement about depth, not subject, so it costs an
edit rather than a miss.

At the time this was written off as acceptable: "PARTIAL remains deliberately
noisy: 8 true gaps land there. That is the intended direction of error." That
judgement was wrong, and part 3 explains why and what replaced it.

## What this does not yet do

- Only parses the numbered-paragraph ITT format. Real documents arrive as PDF,
  Word and spreadsheet response templates, which is the next parsing problem.
- Lexical matching only. Semantic embeddings would catch rewording the token
  overlap misses, at the cost of needing a model call per requirement.
- No draft generation. Every answer shown is one a human already wrote and
  approved; the tool only decides which one to put in front of them.

---

# Part 2 — the real-document test

> **The results in this part are withdrawn.** The ground truth they were scored
> against was wrong, in the tool's favour. Part 4 sets out what was wrong and
> gives the corrected figures. The text below is kept as it was written in
> October 2026, because the two parser failures it describes were real and the
> fixes are still in the code.

The calibration above was done against one synthetic Markdown file with tidy
numbered questions. That file was written to be parseable, which made the
measurement worthless as evidence about real tenders. So the parser was run
against ten genuine documents pulled from the Contracts Finder OCDS API.

## What happened

| | |
|---|---|
| Phantom requirements from documents containing no questions | **358** |
| Requirements found in the two documents that do contain questions | **0** |

Precision 0%. Recall 0%.

Two separate failures, both invisible in the synthetic test:

**It mined contracts.** `lincs_journey.pdf` is a Lincolnshire County Council
call-off contract. It has 314 numbered items and not one of them is a question —
they are contract clauses. The parser extracted 188 of them as requirements to
answer. `creative_c.pdf` (scheme rules) gave another 131. A bid team handed that
output would have a work queue full of clauses nobody has to respond to.

**It missed every real question.** Real question sets are not numbered
paragraphs. They are tables: `Heading | Question | Requirement` in a Word
response template, or `Q1A | Organisation Overview | Max Score` in a question
schedule. The parser read paragraphs only, so it found nothing in either of the
documents that actually contained questions.

## What changed

`ingest.py` now does two things the first version did not.

**Classify before extracting.** Each document is scored for contract language
("the Supplier shall", "notwithstanding", "in accordance with Clause") and
question language ("please describe", "max score", "weighting") per 1000 words,
and checked for a question matrix. A document is only mined if it is a question
set. Contracts are refused with a message saying why.

**Three extraction strategies, chosen by structure.** A table matrix (the
dominant real format), labelled questions in running text, and numbered
paragraphs. Numbered paragraphs now additionally require the item to actually ask
for something — the guard whose absence caused the contract mining.

Two smaller fixes came out of the real documents: a scoring rubric
(`4 = excellent, 3 = good`) was being read as a question table, so a question
reference now has to carry a dot or a section letter rather than being a bare
digit; and real PDFs fragment one question set across a dozen section tables, so
every qualifying table is collected rather than only the largest.

## Result on the same ten documents

| | before | after |
|---|---|---|
| Classification accuracy | — | **70%** (7/10) |
| Contracts correctly refused | 0/2 | **2/2** |
| Requirements recall | 0/81 | **80/81 (99%)** |
| Phantom requirements | **358** | **1** |

The three misclassifications are all the same error in the same direction:
prose documents called question sets. That is the harmless direction — extraction
then finds nothing, so the cost is a document opened unnecessarily. No contract
was misclassified as a question set, which is the error that matters.

The one missed requirement is in `creative_a.pdf`, where PDF table extraction
splits a section table across a page break and loses a row. The Word version of
the same tender extracts all 59.

## A result worth reading correctly

Running the real Creative United ITT against the answer library gives 4 reuses
out of 59. That is not a failure — the library holds IT reseller answers and
that tender is for a musical instrument finance scheme. The tool is correctly
reporting that this bid cannot be built from this answer bank. Reuse rate is a
property of the pairing, not a score the tool is trying to maximise.

---

# Part 3 — the gaps the tool was hiding

## What was wrong

Version 2 was tuned for one number, REUSE precision, and it got there. The
number it was not held to was the one the README leads with: which requirements
have nothing behind them.

| Version 2 on the sample ITT | manual labels | tool |
|---|---|---|
| Requirements with no source answer | 13 | 5 |
| Scored weighting with no source answer | 30% | 18% |
| Pass/Fail requirements with no source answer | 5 | 1 |

Eight of the thirteen real gaps were reported as PARTIAL, "a useful starting
point exists". Four of those eight were Pass/Fail: company registration (1.4),
the Modern Slavery Act statement (1.6), the pricing schedule (6.1) and
acceptance of terms (6.4). The report told the bid team that one Pass/Fail
question had no answer on file when five did. GAP recall was 5/13, 38%.

Part 1 called this "the intended direction of error". It is not. A gap filed as
PARTIAL drops out of the at-risk weighting and out of the Pass/Fail warning,
which are the two figures a bid manager reads first.

## Cause

Six of the eight had a score of exactly 0.450, which is 1.0 multiplied by the
cross-area penalty. A raw score of 1.0 means "every word of this requirement is
covered by the answer", for requirements the library plainly does not cover.

The similarity score is IDF-weighted coverage of the requirement's words. Words
that appear nowhere in the answer library were given a weight of zero. So for
"confirm your organisation's registered office, company registration number",
the words that make it a company-registration question (registered, office,
registration) were ignored, and the score was computed only over the few generic
words that did appear in the library. One shared word was enough to produce
full coverage.

The logic was backwards. A requirement word that no stored answer contains is
the strongest evidence available that no stored answer covers it.

## Fix

Unseen words now take the weight the IDF formula gives a word with document
frequency zero, `log(n)`, the maximum. This is one line, and it follows from the
formula rather than from the labels.

It changes the scale of every score, so the two thresholds had to be set again.
`calibrate.py` does that against a cost table written down before fitting (a gap
called REUSE costs 10, a gap called PARTIAL 2, a missed reuse 1 or 2), and
reports the result two ways.

| | v2 | v3, in-sample | v3, leave-one-out |
|---|---|---|---|
| REUSE precision | 95% (19/20) | 100% (19/19) | 95% (19/20) |
| REUSE recall | 95% (19/20) | 95% (19/20) | 95% (19/20) |
| GAP precision | 100% (5/5) | 100% (13/13) | 100% (12/12) |
| GAP recall | 38% (5/13) | 100% (13/13) | 92% (12/13) |
| Real gaps called REUSE | 0 | 0 | 0 |

Thresholds moved from 0.50 / 0.30 to 0.31 / 0.16. The distinctive-token floor
and the cross-area penalty are unchanged.

One correction to the sample itself was made at the same time: its question
weightings added up to 123%, which no real ITT would. One point was taken off
each of the 23 questions weighted 3% or more, so they now total 100%. No
question text and no label changed, and weightings play no part in matching.
The weighting figures in the table above use the corrected values.

## How far to trust it

The leave-one-out column is the one to quote. It is still generous:

- It re-fits only the two thresholds. The scoring formula, the token floor and
  the penalty were all designed while looking at this document.
- The sample ITT and the answer library were written by the same person, so
  they share vocabulary in a way a real tender and a real answer bank would not.
- 35 labels. One requirement moving is three percentage points.
- The margin between the highest-scoring gap (0.147) and the lowest-scoring
  partial (0.175) is thin. On a second document that boundary will move.

What would settle it is a second tender, labelled by someone who has not seen
the scores, against a real answer bank. That has not been done.

---

# Part 4 — the October ground truth was wrong

Before publishing, the real documents were downloaded again and each one was
read in full, so that extraction could be scored question by question instead
of by totals. The October ground truth did not survive that.

## What was wrong with it

1. **Two of the ten documents were not documents.** `mod_supply.pdf` and
   `chemonics.docx` were Contracts Finder's 403 error page saved under a PDF and
   a Word filename. Both were labelled UNREADABLE and counted as two correct
   classifications. "70% on ten documents" was five right out of eight.
2. **The Creative United ITT was labelled with 10 questions. It has 17**
   (B1 to B8, C1 to C4, D1, E1, E2, F1, F2).
3. **The Leicester College pair was labelled the wrong way round.** The response
   form, which holds all twelve questions, was labelled as containing none. The
   specification, which only names the twelve in a scoring table, was labelled
   as the question set. The tool had extracted the twelve titles from the
   scoring table and nothing from the form, and the labels matched the tool.
4. **The evaluation brief was labelled as prose with no structure.** It lists
   what suppliers must submit under six headings.
5. **Recall was a comparison of totals.** Finding 59 items where 59 exist scored
   as perfect whether or not they were the right 59.

Points 1 and 5 were known and were stated in the README's fine print at the
time. Points 2, 3 and 4 were not known to anyone until the documents were read
again.

The common cause: the ground truth was written in the same session as the
parser, with the tool's output in view, and was not checked against the
documents independently. A test labelled that way measures agreement with the
tool, not accuracy.

## What the October code scores against corrected labels

Nine documents (the response template used in October could not be obtained
again and is excluded; see `real/SOURCES.md`). Run with the code as it stood in
October.

| | reported in October | corrected |
|---|---|---|
| Requirement recall | 99% (80/81, by count) | **34%** (10/29, by reference) |
| Evaluation brief, six unnumbered items | not counted | 0 of 6 |
| Phantom requirements | 1 | **12** (the Leicester scoring-table titles) |
| Classification accuracy | 70% (7/10) | 78% (7/9) |
| Contracts refused | 2/2 | 2/2 |

One caveat on the comparison: the documents were downloaded again in December,
so they are the same notices but not guaranteed to be byte-for-byte the same
files, and the PDF library may have changed version. The 34% is what the
October code does on the documents as they are now.

## What was failing

**Tables split by section and by page.** The Creative United questions sit in
five section tables on pages 20 to 25 of a PDF. Page breaks cut them into
smaller pieces, several with one or two questions and no header row, and with
three, five or seven columns depending on how merged cells fell. The parser accepted a
table only if it held at least three question references, so it took the two
largest pieces and dropped the rest: 9 of 17 found.

**Questions in their own boxes.** The Leicester form gives each question a box.
Q1A to Q2 are written inside a one-cell table. Q3 to Q10 are a heading
("Q3. Geographical Scope") with the question in a table beneath. The parser
read paragraphs and tables separately, discarded one-row tables, and so never
saw a heading next to its box: 1 of 12 found.

**A scoring summary mistaken for the questions.** The Leicester specification
has a table of reference, title and maximum score. It looks exactly like a
question table and contains no questions: 12 phantom requirements.

## What changed

1. Once a document is known to contain a question table, any other table with a
   question reference beside a cell of text is treated as part of it, whatever
   its column count. A reference-less first row is joined to the question above.
2. Word documents are read in document order, so a labelled heading is tied to
   the box that follows it, and a question inside its own box is read whole.
3. A table whose rows never ask for anything and are mostly under 60 characters
   is treated as an index. It is not extracted, and the tool says the questions
   are in another document.

Smaller changes made alongside: each question's maximum marks are kept, and
"not scored" is no longer reported as Pass/Fail.

## Result on the same nine documents

| | October code | current code |
|---|---|---|
| Recall, by reference | 34% (10/29) | 100% (29/29) |
| Precision, by reference | 100% (10/10) | 100% (29/29) |
| Evaluation brief, six unnumbered items | 0 of 6 | 0 of 6 |
| Phantom requirements | 12 | 0 |
| Classification accuracy | 7/9 | 7/9 |
| Contracts refused | 2/2 | 2/2 |

## How far to trust it

Not far yet, and the 100% least of all.

- **It is in-sample.** The three fixes were written while looking at these nine
  documents and then scored on the same nine. That is what part 2 did, and it
  is how part 2 came to report 99%.
- **Three tenders.** The 29 scored questions come from two documents. Any
  format not represented here is untested.
- **One format is known not to work.** The evaluation brief states its response
  requirements as unnumbered headings. There is no strategy for that, and it
  scores 0 of 6.
- **Classification was left alone.** Both errors are documents wrongly called
  question sets from which nothing is then extracted. The cost is an
  unnecessary look, but it is 2 wrong out of 9.
- **The labels were made by the same process as the code.** They have now been
  made by reading the documents, and are item by item, but they are not blind.

The test that would mean something is a batch of documents the code has never
been run on, labelled before the tool sees them, run once, and reported
whatever the result. Part 5 is that test.

---

# Part 5 — the unseen-file test

Parts 2 and 4 both scored the parser on documents it had been fixed against.
This part does not.

## Method

1. **Selection by rule.** Contracts Finder search, tender stage, published 1 to
   21 December 2026, first 100 results in publication order. One notice per
   buyer, skipping the six buyers from the earlier test. Up to two PDF or Word
   attachments per notice, in listed order, stopping at twelve files. The rule
   was applied before any document was opened and is saved in
   `real/unseen/selection.json`.
2. **Labels first.** Each document was read in full and labelled: what it is,
   and every item a bidder must respond to. Questions with a reference are
   listed by reference. Questions without one are listed with a phrase from the
   question, and an extracted requirement is credited to at most one of them.
3. **Committed before the run.** The labels and the scoring code were committed
   to this repository before the tool was run on any of the twelve. No
   extraction or matching code changed in that commit or afterwards.
4. **One run.** The output below is that run.

## Result

| Document | What it is | Questions | Found |
|---|---|---|---|
| NHS trust signage tender | Instructions with 11 labelled questions | 11 | 11 |
| NCFE request for information | Numbered questions and capability tables | 50 | 31 |
| National Trust tender | Bullets, then a pass/fail question table | 21 | 13 |
| Youth Futures Foundation tender | Five numbered points in a brief | 5 | 0 |
| Oswestry application form | Unnumbered prompts as sentences | 12 | 0 |
| Oswestry tender pack | Table of mandatory submission rows | 8 | 0 |
| Seaford application form | Question tables with no references | 9 | 0 |
| Seaford contract specification | Restates three quality questions | 3 | 0 |
| Palladium response form | Two-column form, prompt in right cell | 3 | 0 |
| Brockworth tender | Four documents in one file, price only | 3 | 0 |
| Palladium request for quotation | Terms of reference, no questions | 0 | 0 |
| Brockworth appendix | Two aerial photographs | 0 | 0 |

| | |
|---|---|
| Recall, all questions pooled | **44%** (55/125) |
| Recall, per document, each weighted equally | **22%** over 10 documents |
| Precision | 96% (55/57) |
| Phantom requirements from documents with no questions | 0 |
| Classification accuracy | 82% (9/11, the composite file not scored) |

For comparison, the same code scores 100% (29/29) on the nine documents it was
fixed against. The gap between 100% and 44% is the size of the in-sample
effect, and the reason parts 2 and 4 could not be trusted on their own.

## What it found and what it missed

**It reads questions that carry a reference.** The 55 it found are all either
table rows with a reference in the first column or paragraphs labelled
"Question 1". On the signage tender, laid out that way throughout, it found all
eleven, including three different questions that share the number 1.

**It misses nearly everything else.** Of the 70 missed:

- 19 in the NCFE document are numbered questions in running text ("9.1.1.
  Please provide..."). The numbered-paragraph strategy only accepts two-part
  numbers, and is never reached once a question table has been found.
- 8 in the National Trust document: five bullets with no reference, and three
  questions from its reference table (1.12, 2.2 and 2.3). The cause of those
  three has not been diagnosed.
- 43 across seven documents are questions with no reference at all: prompts as
  plain sentences, question tables without a reference column, two-column
  forms, and one list numbered 5 to 9.

**It does not invent.** Two extracted items were not questions (a version
number and a section heading in the NCFE document). Nothing was extracted from
the documents that contain no questions, and no contract was mined.

**Two classification errors.** A tender brief and a short tender pack were
called information documents, so the tool would have told a bid team there was
nothing in them to answer.

## How far to trust it

- **One batch of twelve files from three weeks of notices.** A different month
  would give a different mix. The direction is clear; the second digit is not.
- **Pooled recall is dominated by one document.** The NCFE file holds 50 of the
  125 questions. Per document, the tool found everything once, something twice
  and nothing seven times.
- **Three labels are judgement calls**, made before the run and not changed
  since: the Seaford specification (restates questions answered elsewhere),
  the Oswestry tender pack (mandatory submission rows counted as items) and the
  Brockworth file (a price-only form counted as three items). Excluding all
  three gives 50% pooled (55/111) and 32% per document.
- **The labels were made by the same model that wrote the code**, reading the
  documents before the run. They are item by item and public, so they can be
  checked, but they are not a second person's labels.

## What has not been done

The parser has not been changed in response to this test. Doing so and scoring
it again on these twelve files would repeat the mistake this part was written
to correct. Any further work on extraction needs a fresh unseen batch.
