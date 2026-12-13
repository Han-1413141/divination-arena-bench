"""Check that changing option order preserves content scoring."""
import unittest

from score import grade


class ScoreTests(unittest.TestCase):
    def test_content_and_letters_under_rotation(self):
        original = ["reached", "missed"]
        swapped = original[::-1]
        self.assertEqual(grade({"case": "A"}, "case", original, "reached"), "correct")
        self.assertEqual(grade({"case": "A"}, "case", swapped, "reached"), "incorrect")
        self.assertEqual(grade({"case": "B"}, "case", swapped, "reached"), "correct")
        self.assertEqual(grade({"case": "reached"}, "case", swapped, "reached"), "correct")

    def test_denominator_states(self):
        options = ["reached", "missed"]
        self.assertEqual(grade({}, "case", options, "reached"), "not_received")
        self.assertEqual(grade({"case": None}, "case", options, "reached"), "abstained")
        self.assertEqual(grade({"case": "C"}, "case", options, "reached"), "invalid")
        self.assertEqual(grade({"case": ["reached"]}, "case", options, "reached"), "invalid")


if __name__ == "__main__":
    unittest.main()
