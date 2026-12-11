"""对两类事前有真实人答的独立附卷，逐案检查冻结盘的单案查询。"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import assist
import bench
from method_support import event_family, world_charts


class NativeEventCharts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units = {case: edition.unit(case) for case, edition in assist.editions().items()
                     if edition.index[case]["method"] in ("daliuren_recorded", "western_horary")}

    def test_all_registered_originals(self):
        counts = {"daliuren_recorded": 0, "western_horary": 0}
        for case, unit in self.units.items():
            method = unit["method"]
            counts[method] += 1
            with self.subTest(case=case):
                session = assist.CaseSession(case, method)
                self.assertEqual(session.lookup(["chart"]), unit["chart"])
                self.assertTrue(session.lookup(["reference"]))
                self.assertEqual(session.lookup(["form", "questions"]), unit["form"]["questions"])
                self.assertEqual(bench.lookup(unit, "all"), unit["chart"])
                with self.assertRaises(ValueError):
                    assist.CaseSession(case, "daliuren" if method == "daliuren_recorded" else "astrology")
        self.assertEqual(counts, {"daliuren_recorded": 9, "western_horary": 9})

    def test_read_recorded_transmissions_and_calendar(self):
        for case, unit in self.units.items():
            if unit["method"] != "daliuren_recorded":
                continue
            chart = unit["chart"]
            with self.subTest(case=case):
                for row in chart["heaven_earth"]:
                    self.assertEqual(bench.lookup(unit, "heaven_earth", row["earth"]), row)
                for i, lesson in enumerate(chart["lessons"], start=1):
                    self.assertEqual(bench.lookup(unit, "lesson", i), lesson)
                for label, row in zip(("初", "中", "末"), chart["transmissions"]):
                    self.assertEqual(bench.lookup(unit, "transmission", label), row)
                self.assertEqual(bench.lookup(unit, "calendar", "公历当地时刻"), chart["公历当地时刻"])
                self.assertEqual(bench.lookup(unit, "calendar", "原记四柱"), chart["原记四柱"])
                self.assertEqual(bench.lookup(unit, "record", "版本说明"), chart["版本说明"])

        exceptional = self.units["HR61F5489242F"]
        self.assertNotIn("course", bench.lookup(exceptional, "index"))
        self.assertNotIn("可复算组合", bench.lookup(exceptional, "record"))
        rows = event_family.guide("daliuren_recorded", exceptional["case_id"], "transmission")["facts"]
        self.assertEqual([row["branch"] for row in rows], ["酉", "戌", "未"])
        with self.assertRaises(ValueError):
            bench.lookup(exceptional, "lesson", 0)

    def test_two_house_systems_and_original_times(self):
        utc = {"AH47DC9E12": "2011-11-02T19:05:00+00:00", "AH8A50D28C": "2011-08-01T14:36:00+00:00"}
        for case, expected_time in utc.items():
            unit = self.units[case]
            chart = unit["chart"]
            with self.subTest(case=case):
                self.assertEqual(bench.lookup(unit, "calendar", "utc"), expected_time)
                self.assertEqual(bench.lookup(unit, "positions", "Moon"), chart["天体"]["月亮"])
                self.assertEqual(bench.lookup(unit, "angles", "asc"), chart["四轴"]["上升"])
                self.assertEqual(set(bench.lookup(unit, "house_cusps", 7)), {"Regiomontanus", "Placidus"})
                for name, data in chart["分宫"].items():
                    for number, cusp in data["宫头"].items():
                        result = bench.lookup(unit, "houses", name + ":" + number)
                        self.assertEqual(result["宫头"], cusp)
                        self.assertEqual(set(result["按黄经落入本宫"]), {
                            k for k, v in chart["天体"].items() if v["按黄经分宫"][name] == int(number)
                        })
                expected = [row for row in chart["主要相位_绝对偏差不超过8度"] if set(row["两星"]) == {"太阳", "月亮"}]
                self.assertEqual(bench.lookup(unit, "aspect_pairs", "月亮，太阳"), expected)
                self.assertEqual(world_charts.lookup(unit, "aspect_pairs", "Sun,Moon"), expected)
                self.assertEqual(bench.lookup(unit, "fortune", "太阳真高度"), chart["太阳真高度"])
                with self.assertRaises(ValueError):
                    bench.lookup(unit, "house_cusps", "Placidus:0")
                with self.assertRaises(ValueError):
                    bench.lookup(unit, "aspect_pairs", "Sun,Sun")


if __name__ == "__main__":
    unittest.main()
