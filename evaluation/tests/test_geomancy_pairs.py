import unittest

import bench
from geomancy_pairs import run


class GeomancyPairTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edition = run.source_edition()
        cls.registry = bench.read(run.HERE / "manifest.json")

    def test_uses_the_original_four_mothers_and_questions(self):
        changed_counts = []
        for case_id in self.edition.index:
            original = self.edition.paper(case_id)
            native = [house["marks"] for house in original["chart"]["houses"]]
            west = run.checked_view(self.edition, self.registry, case_id, "western_15")
            arabic = run.checked_view(self.edition, self.registry, case_id, "islamic_16")
            for view in (west, arabic):
                self.assertEqual(view["form"]["questions"], original["form"]["questions"])
                self.assertEqual(view["form"].get("context"), original["form"].get("context"))
                self.assertEqual(view["chart"]["mothers_top_down"], native[:4])
            self.assertEqual([r["dot_rows"] for r in west["chart"]["figures"]], native[:15])
            compared = ["".join(map(str, r["marks"])) for r in arabic["chart"]["figures"]]
            for row in arabic["chart"]["figures"]:
                self.assertTrue(row["names_in_1920_comparative_table"])
                if row["marks"] == [1, 2, 1, 2]:
                    evidence = row["name_comparison_1952"]
                    self.assertIsNone(evidence["unambiguous_name"])
                    self.assertGreaterEqual(len(evidence["readings"]), 2)
            self.assertEqual(len(compared), 16)
            self.assertEqual(compared[:4], native[:4])
            changed_counts.append(sum(left != right for left, right in zip(compared, native)))
        self.assertEqual(sorted(changed_counts), [4, 6, 9, 9, 9, 9])

    def test_does_not_count_profiles_as_independent_events(self):
        self.assertEqual(self.registry["distinct_source_events"], 6)
        self.assertEqual(set(self.registry["profiles"]), {"western_15", "islamic_16"})
        for profile in self.registry["profiles"].values():
            self.assertEqual(set(profile["cases"]), set(self.edition.index))
            self.assertEqual(profile["score_items"], 7)
        self.assertEqual(self.registry["historical_readers_observed_using_these_profiles"], 0)
