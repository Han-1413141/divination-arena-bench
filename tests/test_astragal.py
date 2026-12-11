import itertools
import unittest

from method_support.astragal import FACES, WITNESS, chart


def observed(faces):
    return chart({"witness": WITNESS, "faces": list(faces)})


class AstragalTest(unittest.TestCase):
    def test_inscribed_entries_with_equal_totals(self):
        for faces, ordinal in [
                ([6, 1, 1, 4, 1], "XI"), ([1, 3, 3, 3, 3], "XII"), ([4, 4, 3, 1, 1], "XIII")]:
            row = observed(faces)
            self.assertEqual(row["total"], 13)
            self.assertEqual(row["edition_entry"]["section"], ordinal)
            self.assertEqual(row["observed_faces"], faces)
        self.assertEqual(observed([1, 3, 3, 3, 4])["edition_entry"]["divinity_zh"], "波塞冬")

    def test_all_observation_combinations(self):
        combinations = list(itertools.combinations_with_replacement(FACES, 5))
        self.assertEqual(len(combinations), 56)
        rows = [observed(combo) for combo in combinations]
        self.assertEqual(sum(row["entry_available"] for row in rows), 9)
        self.assertTrue(all(sum(row["counts"].values()) == 5 for row in rows))
        self.assertIsNone(observed([6] * 5)["edition_entry"])

    def test_invalid_faces_and_other_traditions(self):
        for faces in ([1] * 4, [1] * 7, [True, 1, 1, 1, 1], [1, 1, 2, 4, 6], [1.0] * 5):
            with self.assertRaises(ValueError):
                observed(faces)
        for record in ({"witness": "Bura", "faces": [1] * 5},
                       {"witness": WITNESS, "faces": [1] * 5, "outcome": "x"}):
            with self.assertRaises(ValueError):
                chart(record)
