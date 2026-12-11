"""发行目录按赛事材料及盘的取得方式分开计量。"""
from pathlib import Path
import unittest

import bench
import method_intake


ROOT = Path(method_intake.__file__).parent


class HistoricalEventCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = bench.read(method_intake.CATALOG)

    def test_recorded_and_derived_liuren_are_separate(self):
        row = method_intake.resolve("daliuren_recorded", self.catalog)
        self.assertEqual(row["id"], "cn.liuren")
        self.assertEqual(method_intake.resolve("daliuren", self.catalog)["id"], row["id"])
        groups = {(s["method"], s["layer"]): s for s in row["scored_sets"]}
        recorded = groups["daliuren_recorded", "supplement"]
        paired = groups["daliuren", "paired"]
        self.assertEqual((paired["cases"], paired["scored_slots"]), (55, 55))
        self.assertEqual((recorded["case_packets"], recorded["scored_slots"]), (9, 9))
        self.assertEqual(recorded["manifest"], "supplements/daliuren-recorded/manifest.json")
        self.assertEqual(paired["manifest"], "paired/daliuren/manifest.json")
        self.assertTrue(recorded["event_evidence"]["chart_condition"])
        self.assertIsNone(recorded["human"])

    def test_horary_kind_and_reading_program(self):
        row = method_intake.resolve("western_horary", self.catalog)
        self.assertEqual(row["id"], "eu.horary")
        groups = {s["manifest"]: s for s in row["scored_sets"] if s["method"] == "western_horary"}
        group = groups["supplements/western-horary/manifest.json"]
        self.assertEqual(sorted(g["case_packets"] for g in groups.values()), [2, 2, 5])
        self.assertEqual((group["case_packets"], group["scored_slots"]), (2, 2))
        self.assertEqual(group["manifest"], "supplements/western-horary/manifest.json")
        self.assertIn("宫制", group["event_evidence"]["chart_condition"])
        self.assertIsNone(group["human"])
        view, = (s for s in row["case_view_routes"] if s["manifest"] == group["manifest"])
        self.assertTrue((ROOT / view["reading_program"]).is_file())
        self.assertEqual(view["manifest"], group["manifest"])

    def test_registry_and_edition_counts_match(self):
        self.assertEqual(self.catalog["version"], "1.7")
        self.assertEqual(len(self.catalog["entries"]), 209)
        for term in ("daliuren_recorded", "western_horary"):
            entry = method_intake.resolve(term, self.catalog)
            for group in (s for s in entry["scored_sets"] if s["method"] == term):
                manifest = bench.read(ROOT / group["manifest"])
                self.assertEqual({case["method"] for case in manifest["cases"]}, {term})
                self.assertEqual(group["scored_slots"], sum(len(c["qids"]) for c in manifest["cases"]))
                self.assertEqual(group["case_packets"], len(manifest["cases"]))

    def test_public_interface_names_resolve_to_the_registered_tradition(self):
        for row in self.catalog["entries"]:
            for key in row["public_interface_ids"]:
                with self.subTest(key=key):
                    self.assertEqual(method_intake.resolve(key, self.catalog)["id"], row["id"])
