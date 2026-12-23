import json
import subprocess
import unittest
from unittest.mock import patch

from check import ROOT, grade, make_cases, python_verify, run


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.vectors = json.loads((ROOT / "vectors.json").read_text())
        self.cases = make_cases(self.vectors)
        self.rows = [{"id": c["id"], "valid": c["expected"]} for c in self.cases]

    def test_reference_counts(self):
        self.assertEqual(len(self.cases), 20)
        self.assertEqual(sum(c["expected"] for c in self.cases), 5)
        self.assertEqual(len({c["id"] for c in self.cases}), 20)

    def test_empty_message_is_bytes_not_text(self):
        self.assertEqual(self.cases[0]["message"], "")
        self.assertEqual(self.cases[1]["message"], "00")
        self.assertTrue(python_verify(self.cases[0]))
        self.assertFalse(python_verify(self.cases[1]))

    def test_missing_vector(self):
        with self.assertRaises(ValueError):
            make_cases(self.vectors[1:])

    def test_malformed_key_is_an_input_error(self):
        self.vectors[0]["key"] = "00"
        with self.assertRaises(ValueError):
            make_cases(self.vectors)

    def test_case_order_does_not_matter(self):
        self.assertEqual(grade(self.cases, self.rows[::-1]), [])

    def test_partial_perfect_report_is_incomplete(self):
        with self.assertRaisesRegex(ValueError, "Missing 15"):
            grade(self.cases, self.rows[::4])

    def test_empty_run_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "Missing 20"):
            grade(self.cases, [])

    def test_duplicate_cannot_replace_missing_case(self):
        self.rows[-1] = self.rows[0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            grade(self.cases, self.rows)

    def test_unknown_case(self):
        self.rows[0]["id"] = "unlisted"
        with self.assertRaisesRegex(ValueError, "Unknown"):
            grade(self.cases, self.rows)

    def test_strict_json_types(self):
        for value in (1, "true", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.rows[0]["valid"] = value
                grade(self.cases, self.rows)

    def test_accept_everything_fails_15(self):
        for row in self.rows:
            row["valid"] = True
        self.assertEqual(len(grade(self.cases, self.rows)), 15)

    def test_reject_everything_fails_5(self):
        for row in self.rows:
            row["valid"] = False
        self.assertEqual(len(grade(self.cases, self.rows)), 5)

    @patch("check.subprocess.run", side_effect=subprocess.TimeoutExpired("node", 15))
    def test_timeout_is_not_a_signature_verdict(self, _):
        with self.assertRaises(subprocess.TimeoutExpired):
            run(self.cases)

    def test_both_real_runtimes(self):
        result = run(self.cases)
        self.assertTrue(result["passed"], result["mismatches"])


if __name__ == "__main__":
    unittest.main()
