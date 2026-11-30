import tempfile
import unittest
from pathlib import Path

from review_baseline import load_labels, summarize


class ReviewBaselineTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "schema": "docorganizer-baseline-v1",
            "documents": [
                {"path": "a.pdf", "decision": "AUTO", "subject": "A"},
                {"path": "b.pdf", "decision": "AUTO", "subject": "B"},
                {"path": "c.pdf", "decision": "REVIEW", "subject": "C"},
            ],
        }

    def test_partial_review_does_not_claim_complete_rate(self):
        result = summarize(self.report, {"a.pdf": "B", "c.pdf": "C"})
        self.assertEqual((result["auto_reviewed"], result["auto_pending"], result["auto_errors"]), (1, 1, 1))
        self.assertFalse(result["review_complete"])

    def test_empty_review_has_no_error_rate(self):
        self.assertIsNone(summarize(self.report, {})["auto_error_rate"])

    def test_unknown_label_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize(self.report, {"missing.pdf": "A"})

    def test_duplicate_and_empty_labels_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "labels.csv"
            path.write_text("path,subject\na.pdf,A\na.pdf,B\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_labels(path)
            path.write_text("path,subject\na.pdf,\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_labels(path)


if __name__ == "__main__":
    unittest.main()
