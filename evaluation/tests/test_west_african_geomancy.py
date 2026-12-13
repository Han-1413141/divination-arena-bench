"""逐宫核对三份参照盘和本案原记，并检查单案输入与排女版本的区别。"""
from pathlib import Path
import unittest

import assist
import bench
import chart
from order_check import rotated_question
from method_support.west_african_geomancy import PROGRAM, build

ROOT = Path(__file__).resolve().parents[1]
CASE = "EV-C87D6A52B4"
ANNEX = ROOT / "supplements" / "west-african-geomancy"
VECTORS = bench.read(ROOT / "method_support/west_african_geomancy_vectors.json")


class WestAfricanGeomancy(unittest.TestCase):
    def test_three_complete_boards(self):
        self.assertEqual(len(VECTORS["calibration"]), 3)
        for row in VECTORS["calibration"]:
            with self.subTest(row=row["id"]):
                board = chart.build(PROGRAM, {"mothers": row["mothers"]})["result"]["houses"]
                self.assertEqual([board[str(i)]["marks"] for i in range(1, 17)], row["houses"])
                self.assertEqual(board["16"]["formation"]["parents"], [1, 15])

    def test_case_and_reported_derived_houses(self):
        edition = bench.Edition(ANNEX)
        unit = edition.unit(CASE)
        session = assist.CaseSession(CASE, "is.raml")
        for house in unit["chart"]["houses"]:
            i = str(house["house"])
            self.assertEqual(session.lookup(["reference", "houses", i, "marks"]), house["marks"])
            self.assertEqual(bench.lookup(unit, "house", i), house)
        for i, observed in VECTORS["case_observations"][CASE].items():
            self.assertEqual(session.lookup(["reference", "houses", i, "marks"]), observed)
        self.assertEqual(len(session.lookup(["form", "questions"])), 2)
        with self.assertRaises(bench.BenchError):
            session.lookup(["cases", CASE])
        with self.assertRaises(bench.BenchError):
            assist.CaseSession(CASE, "tarot")

    def test_choice_rotation_keeps_the_other_question_and_chart(self):
        edition = bench.Edition(ANNEX)
        paper = edition.paper(CASE)
        alternate = rotated_question(edition, CASE, "Q1")
        other = alternate["paper"]
        first, second = other["form"]["questions"]
        self.assertEqual(first["options"], list(reversed(paper["form"]["questions"][0]["options"])))
        self.assertEqual(second, paper["form"]["questions"][1])
        self.assertEqual(other["chart"], paper["chart"])
        self.assertEqual(edition.paper(CASE), paper)
        with self.assertRaises(bench.BenchError):
            rotated_question(edition, CASE, "Q2")

    def test_all_published_cases_match_their_sixteen_house_packets(self):
        edition = bench.Edition(ANNEX)
        binding = bench.read(ROOT / "forms/v15_geomancy_inputs.json")
        self.assertEqual(binding["manifest_sha256"], edition.sha256)
        self.assertEqual(set(binding["cases"]), set(edition.index))
        for case, row in edition.index.items():
            session = assist.CaseSession(case, row["method"])
            self.assertEqual(binding["cases"][case]["assisted_paper_sha256"], session.sha256)
            self.assertEqual(binding["cases"][case]["unit_sha256"], row["sha256"])
            for original in edition.unit(case)["chart"]["houses"]:
                computed = session.lookup(["reference", "houses", str(original["house"])])
                self.assertEqual((computed["house"], computed["marks"]), (original["house"], original["marks"]))
                if original.get("local_name"):
                    self.assertEqual(computed["local_name"], original["local_name"])

    def test_daughter_order_depends_on_edition(self):
        mothers = ["1121", "2212", "2212", "2121"]
        local = build(PROGRAM, {"mothers": mothers})
        by_rows = [[int(c) for c in m] for m in mothers]
        other = chart.build("is.raml", {"mothers": by_rows})
        local_daughter = local["houses"]["5"]["marks"]
        self.assertEqual(local_daughter, "1222")
        reverse_daughter = "".join(str(i) for i in other["result"]["figures"][4]["marks"])
        self.assertEqual(reverse_daughter, "1221")
        self.assertNotEqual(local_daughter, reverse_daughter)

    def test_invalid_and_unattested_names(self):
        for value in ([], ["1111"] * 3, ["1111"] * 5, ["1111", "1111", True, "1111"],
                      ["1111", "1111", "2０21", "1111"], [1111] * 4):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build(PROGRAM, {"mothers": value})
        with self.assertRaises(ValueError):
            build(PROGRAM, {"mothers": ["1111"] * 4, "case_id": CASE})
        self.assertIsNone(build(PROGRAM, {"mothers": ["1121"] * 4})["houses"]["1"]["local_name"])
