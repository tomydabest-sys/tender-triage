# Tender triage

**Give it a tender and your old answers. It tells you which questions you can
already answer, and which ones you have nothing for.**

![How it works: you give it a tender and your past answers. It checks the document, pulls out every question and looks for a past answer to each. Every question comes back as reuse, partial or gap.](images/how-it-works.svg)

## The problem

Bidding for public sector work means answering a lot of questions. An IT
reseller bidding for a four-year council framework answers 30 to 80 scored
questions per submission.

Most of those answers already exist somewhere in an old bid. Writing isn't the
slow part. The slow part is:

- working out which old answer fits which new question
- spotting the questions nobody has ever answered
- finding out on the final weekend that the question worth 10% of the score is
  still blank

This tool does that sorting for you.

## What you get

Every question in the tender comes back with one of three labels:

| Label | What it means | What to do |
|---|---|---|
| 🟢 **REUSE** | You've answered this before | Lift the old answer and edit it |
| 🟡 **PARTIAL** | You have something close | Get a person to look |
| 🔴 **GAP** | Nothing to start from | Someone has to write it |

Anything that isn't a REUSE goes into a to-do list for the team that owns it.
Questions that would get the bid thrown out if left blank go at the very top.

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/report-dark.png">
  <img src="images/report-light.png" alt="The report for the sample tender. 19 questions answerable from existing material, 3 partial, 13 with nothing to start from, and 5 pass/fail questions with no source. Below that, the five pass/fail questions listed, then a to-do list grouped by team.">
</picture>
</p>

That's the report for the sample tender in this repo. It's made up, but built
like a real one: a council buying laptops, tablets and IT support. Out of 35
questions:

- **19** already have an answer
- **3** have something close
- **13** have nothing, and five of those are pass/fail, so a blank answer sinks
  the whole bid

The full version is in [triage_report.md](triage_report.md).

## Try it

You need Python 3. There is nothing else to install for the sample.

```bash
git clone https://github.com/tomydabest-sys/tender-triage.git
cd tender-triage
python3 tender_triage.py sample_itt.md answer_library.json
python3 report_html.py triage_output.json
```

Then open `triage_report.html` in your browser. On Windows, type `python`
instead of `python3` if that doesn't work.

## Use it on your own tender

```bash
pip install -r requirements.txt     # only needed for PDF and Word files
python3 tender_triage.py your_tender.pdf your_answers.json
```

- **Tender:** `.pdf`, `.docx`, `.md` or `.txt`.
- **Answers:** a JSON file shaped like [answer_library.json](answer_library.json).
  That's a list of answers, each with an `id`, `title`, `text` and `tags`.
- **Results** land in the folder you run it from and replace the last run's.
- **Teams:** questions are sent to teams by keyword. The keyword lists are
  written for IT bids, so edit `CATEGORIES` in `tender_triage.py` for another
  sector.

No API key. No AI model. The same input always gives the same output.

It works when the questions carry a reference number or a "Question 1" label.
On tenders that ask their questions as plain sentences it will often find
nothing, and it says so instead of guessing.

Give it a contract by mistake and it says so, instead of inventing questions:

```
lincs_journey.pdf: CONTRACT — not a question set, nothing to triage.
  Numbered items in this document are contract clauses, not questions.
```

Give it the document that only lists the questions by title, and it tells you
to go and find the one that actually asks them.

## How it decides

There's no AI here, just careful word matching. Four rules stop it being
fooled:

1. **Common words barely count.** A word like "customer" turns up in most
   answers, so sharing it proves very little.
2. **Specific words must match.** To be called a REUSE, the question and the old
   answer have to share at least two words that belong to a particular topic.
3. **Topics should agree.** A security answer matched to a sustainability
   question loses more than half its score, however similar the wording.
4. **Missing words count against a match.** If the question uses words that
   appear in none of your old answers, that is the best sign you have never
   answered it.

Two mistakes are expensive. A wrong REUSE means a question that was never
really answered goes out in a bid nobody re-checked. A gap reported as PARTIAL
means the team thinks it has a head start when it has nothing. The settings are
chosen to avoid both. A wrong GAP only costs someone a read of a question they
didn't need to look at.

## How good is it?

> **Correction, December 2026.** This page used to say the tool found 99% of
> the questions in real tender files. That figure was wrong. The answer key it
> was marked against had been written with the tool's output in view, and it
> left out questions the tool had missed. Marked against an answer key made by
> reading the documents, the same code found 34%. The tool has been fixed since
> and the figures below are the corrected ones, including a test on files it
> had never seen, where it found 44%. [CALIBRATION.md](CALIBRATION.md) parts 4
> and 5 have the detail.

![Three results. Reuse calls it gets right: 73% in the first version, 95% now. Real gaps it reports: 38% before, 92% now. Real questions it finds in tender files it had never seen: 44%, 55 of 125, with none found in 7 of the 10 files.](images/before-after.svg)

There are three separate tests. The third is the one that matters most.

**Test 1: does it match questions to the right answers?**
Checked against 35 labelled questions in the sample tender.

| Measure | Fitted | Held out |
|---|---|---|
| When it says REUSE, it's right | 100% (19/19) | 95% (19/20) |
| Reusable answers it found | 95% (19/20) | 95% (19/20) |
| When it says GAP, it's right | 100% (13/13) | 100% (12/12) |
| Real gaps it reported as gaps | 100% (13/13) | 92% (12/13) |
| Real gaps wrongly called reusable | 0 | 0 |

"Fitted" means the settings were chosen using these same 35 labels, so that
column flatters the tool. "Held out" scores each question with settings chosen
from the other 34. That is the column to trust.

**Test 2: can it read real tender documents?**
Checked against nine files from six Contracts Finder notices (the UK
government's register of public contracts). Each question is checked by its
reference number, not by counting.

| Measure | Result |
|---|---|
| Real questions found | 100% (29/29) |
| Things it called questions that weren't | 0 |
| Questions found in the one layout it can't read | 0 of 6 |
| Worked out what kind of document it was | 78% (7/9) |
| Contracts correctly turned away | 2/2 |

**Test 3: can it read tender documents it has never seen?**
Twelve more files, chosen by a fixed rule from December 2026 notices before any
was opened. Each was read and labelled before the tool was run on it, the
labels were committed, and the tool was then run once with no changes.

| Measure | Result |
|---|---|
| Real questions found | 44% (55/125) |
| Average per document | 22% |
| Documents where it found every question | 1 of 10 |
| Documents where it found none | 7 of 10 |
| When it says something is a question, it's right | 96% (55/57) |
| Questions invented from files that have none | 0 |
| Worked out what kind of document it was | 82% (9/11) |

What this shows: it reads questions that carry a reference number in a table,
or a "Question 1" label. It found 11 of 11 in an NHS tender laid out that way.
It finds almost nothing when the questions are plain sentences, headings or
rows with no number, which is how most of the small-council tenders in this
batch were written. When it does report a question it is nearly always a real
one, and it does not make questions up.

[CALIBRATION.md](CALIBRATION.md) covers the four times a figure on this page
turned out to be wrong, what caused each, and what fixed it, and part 5 gives
the unseen-file test in full.

### The fine print

- **Test 2 is marked on the files it was fixed against.** The reading code was
  changed while looking at these nine files, then scored on the same nine.
  Before those changes it found 10 of the 29. Read its 100% as "works on the
  layouts it was built for". Test 3 is the honest measure.
- **Test 3 is one batch of twelve files.** Half of its 125 questions are in one
  document. That is why the per-document average (22%) is given beside the
  overall figure (44%).
- **Some test 3 labels are judgement calls.** Three documents could fairly be
  labelled differently. Leaving them out moves the overall figure from 44% to
  50%. The labels were fixed before the tool ran and were not changed after.
- **Questions with no number are mostly missed.** Plain-sentence prompts,
  headings with no reference, and two-column forms are not read. The code has
  not been changed since test 3, so this is how it stands.
- **Two files are sorted wrongly.** Both are information documents it calls
  question sets. It then finds no questions in them, so the cost is a wasted
  look.
- **Test 1 is small and made up.** One invented tender, with the sample answers
  written by the same person. It has not been scored against a real answer
  bank, because those are private.
- **The real files aren't in this repo.** They belong to other organisations.
  [real/SOURCES.md](real/SOURCES.md) lists where to download each one.
- **The sample tender's weightings used to add up to 123%.** They now add up to
  100%. No question or label changed.

<details>
<summary>Run the tests yourself</summary>

```bash
python3 tender_triage.py sample_itt.md answer_library.json
python3 evaluate.py triage_output.json gold_labels.json     # test 1, fitted
python3 calibrate.py                                        # test 1, held out
python3 -m unittest discover tests                          # checks the figures on this page
```

Tests 2 and 3 need the real files. Download them by hand from the links in
[real/SOURCES.md](real/SOURCES.md), then:

```bash
python3 evaluate_ingest.py real/docs real/ground_truth.json                  # test 2
python3 evaluate_ingest.py real/unseen/docs real/unseen/ground_truth.json    # test 3
```

</details>

## How this was built

I built this with Claude Code. I set the problem and the direction and chose
what to test it against. The model wrote the code. I checked the 35 sample labels myself. The answer keys for the
real files in tests 2 and 3 were made with Claude by reading each document in
full, and for test 3 before the tool was run.

## What's in the box

| File | What it is |
|---|---|
| `tender_triage.py` | The main tool. Sends questions to teams, matches them to answers, writes the report |
| `ingest.py` | Opens the document, checks it's a question set, pulls out the questions |
| `report_html.py` | Turns the results into a web page |
| `evaluate.py` | Test 1: scores the matching (fitted) |
| `calibrate.py` | Test 1: chooses the settings and scores them held out |
| `evaluate_ingest.py` | Test 2: scores the document reading (needs the real files) |
| `tests/` | Checks that fail if a figure on this page stops being true |
| `sample_itt.md` | The made-up sample tender. ITT stands for Invitation to Tender |
| `answer_library.json` | 18 sample past answers |
| `gold_labels.json` | The 35 labels for test 1 |
| `real/ground_truth.json` | Test 2: what each of the nine real files is, and which questions it has |
| `real/unseen/` | Test 3: how the twelve unseen files were chosen, and their answer key |
| `real/SOURCES.md` | Where to download the real files |
| `triage_report.md`, `triage_report.html` | The sample report |
| `CALIBRATION.md` | How each figure was measured, and the four times one was wrong |
| `images/` | The pictures on this page |
| `requirements.txt` | The two packages needed for PDF and Word files |
