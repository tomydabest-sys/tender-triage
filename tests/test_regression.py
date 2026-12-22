"""
Regression checks. Run from the repository root:

    python -m unittest discover tests

They pin the behaviour described in the README, so a change that moves a
headline number fails here before it reaches the documentation.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ingest            # noqa: E402
import tender_triage as tt   # noqa: E402


def run_sample():
    library = json.loads((ROOT / "answer_library.json").read_text(encoding="utf-8"))
    verdict, extracted, _ = ingest.extract(ROOT / "sample_itt.md")
    return verdict, tt.match_answers(extracted, library)


class SampleTender(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verdict, cls.reqs = run_sample()
        cls.gold = json.loads((ROOT / "gold_labels.json").read_text())["labels"]

    def test_extracts_every_requirement(self):
        self.assertEqual(self.verdict, "QUESTION_SET")
        self.assertEqual(len(self.reqs), 35)

    def test_no_gap_is_called_reuse(self):
        wrong = [r["ref"] for r in self.reqs
                 if r["status"] == "REUSE" and self.gold[r["ref"]]["label"] == "GAP"]
        self.assertEqual(wrong, [])

    def test_every_labelled_gap_is_reported_as_a_gap(self):
        missed = [r["ref"] for r in self.reqs
                  if self.gold[r["ref"]]["label"] == "GAP" and r["status"] != "GAP"]
        self.assertEqual(missed, [])

    def test_passfail_gaps_are_all_surfaced(self):
        summary = tt.summarise(self.reqs)
        self.assertEqual(summary["passfail_gaps"], ["1.4", "1.5", "1.6", "6.1", "6.4"])

    def test_unseen_words_count_against_a_match(self):
        # The part 3 bug: a requirement made of words the library has never seen
        # must not score as covered because of one shared generic word.
        library = json.loads((ROOT / "answer_library.json").read_text(encoding="utf-8"))
        req = [{"ref": "x", "question": "Confirm your registered office and company "
                "registration number.", "scoring": "Pass/Fail", "weight_pct": None}]
        self.assertEqual(tt.match_answers(req, library)[0]["status"], "GAP")


class BrokenFiles(unittest.TestCase):
    def test_error_page_saved_as_pdf_is_unreadable(self):
        verdict, reqs, _ = ingest.extract(ROOT / "tests/fixtures/error_page.pdf")
        self.assertEqual((verdict, reqs), ("UNREADABLE", []))

    def test_error_page_saved_as_docx_is_unreadable(self):
        verdict, reqs, _ = ingest.extract(ROOT / "tests/fixtures/error_page.docx")
        self.assertEqual((verdict, reqs), ("UNREADABLE", []))


REAL = ROOT / "real" / "docs"


@unittest.skipUnless((REAL / "creative_a.pdf").exists()
                     and (REAL / "leicester_response_form.docx").exists(),
                     "real documents not downloaded, see real/SOURCES.md")
class RealDocuments(unittest.TestCase):
    """Run only when the third-party documents have been downloaded."""

    def refs(self, name):
        verdict, reqs, evidence = ingest.extract(REAL / name)
        return verdict, [r["ref"].upper() for r in reqs], evidence

    def test_question_tables_split_across_pages(self):
        _, refs, _ = self.refs("creative_a.pdf")
        self.assertEqual(refs, ["B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8",
                                "C1", "C2", "C3", "C4", "D1", "E1", "E2", "F1", "F2"])

    def test_questions_in_their_own_boxes(self):
        _, refs, _ = self.refs("leicester_response_form.docx")
        self.assertEqual(refs, ["1A", "1B", "1C", "2", "3", "4", "5", "6",
                                "7", "8", "9", "10"])

    def test_title_only_scoring_table_is_not_mined(self):
        _, refs, evidence = self.refs("leicester_specification.docx")
        self.assertEqual(refs, [])
        self.assertEqual(evidence["question_index_rows"], 12)

    def test_contracts_are_refused(self):
        for name in ("lincs_journey.pdf", "creative_c.pdf"):
            verdict, refs, _ = self.refs(name)
            self.assertEqual((verdict, refs), ("CONTRACT", []))


UNSEEN = ROOT / "real" / "unseen"


@unittest.skipUnless((UNSEEN / "docs" / "ncfe_rfi.pdf").exists(),
                     "unseen-test documents not downloaded, see real/SOURCES.md")
class UnseenFiles(unittest.TestCase):
    """Pins the published unseen-file result. If extraction changes, this fails,
    and the README figure has to be re-measured on a fresh batch, not edited."""

    def test_published_result_still_holds(self):
        import contextlib, io
        import evaluate_ingest
        out = io.StringIO()
        argv = sys.argv
        sys.argv = ["evaluate_ingest.py", str(UNSEEN / "docs"),
                    str(UNSEEN / "ground_truth.json")]
        try:
            with contextlib.redirect_stdout(out):
                evaluate_ingest.main()
        finally:
            sys.argv = argv
        text = out.getvalue()
        self.assertIn("recall 55/125 = 44%", text)
        self.assertIn("precision 55/57 = 96%", text)
        self.assertIn("Classification accuracy : 9/11", text)


if __name__ == "__main__":
    unittest.main()
