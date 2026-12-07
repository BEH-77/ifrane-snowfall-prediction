"""Checks for numerical-replay comparison without manuscript dependencies."""
import unittest
from verify_delivery import compare_json, check_reference, ROOT


class ReplayVerificationTests(unittest.TestCase):
    def test_accepts_float_roundoff(self):
        compare_json({"probabilities": [0.2, 0.7], "count": 91},
                     {"probabilities": [0.2 + 1e-15, 0.7], "count": 91}, "sample")

    def test_rejects_probability_changes(self):
        with self.assertRaisesRegex(ValueError, "Number differs"):
            compare_json({"p": 0.2}, {"p": 0.2001}, "sample")

    def test_rejects_counts_and_structure_changes(self):
        for actual in ({"count": 92}, {"count": 91.0}, {"count": 91, "unexpected": 1}):
            with self.subTest(actual=actual), self.assertRaises(ValueError):
                compare_json({"count": 91}, actual, "sample")

    def test_reference_check_without_manuscript(self):
        check_reference(ROOT)
