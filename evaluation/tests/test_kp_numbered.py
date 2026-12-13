"""Regression checks for recorded KP numbers, semiarcs and independent cusp samples."""
import json
from pathlib import Path
import unittest

from method_support import kp_numbered
from method_support.world_charts import signed

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "study_resources/kp_numbered/independent_placidus.json"

CASE = dict(horary_number=12, datetime="2012-11-30T18:35:00+05:30", latitude=22.45,
            longitude=88.33333333333333, ayanamsa="Krishnamurti_as_printed",
            ayanamsa_arcsec=86210, node_type="mean")


class NumberedHoraryTests(unittest.TestCase):
    def test_placidus_against_independent_fixtures(self):
        table = json.loads(FIX.read_bytes())
        self.assertGreaterEqual(len(table["selected_fixtures"]), 20)
        for row in table["selected_fixtures"]:
            with self.subTest(latitude=row["latitude"], ascendant=row["ascendant"]):
                cusps, armc = kp_numbered.placidus_from_ascendant(row["ascendant"], row["latitude"], row["obliquity"])
                self.assertAlmostEqual(armc, row["expected_armc"], places=7)
                for observed, expected in zip(cusps, row["cusps_deg"], strict=True):
                    self.assertLess(abs(signed(observed - expected)), 0.000003)

    def test_seed_separate_from_actual_sky(self):
        chart = kp_numbered.build(CASE)
        self.assertEqual(chart["seed"]["start_arcsec"], 16 * 3600 + 13 * 60 + 20)
        self.assertEqual([cusp["house"] for cusp in chart["cusps"]], list(range(1, 13)))
        self.assertAlmostEqual(chart["cusps"][0]["longitude_deg"], 16 + 13 / 60 + 20 / 3600)
        self.assertAlmostEqual(chart["cusps"][6]["longitude_deg"] - chart["cusps"][0]["longitude_deg"], 180)
        self.assertNotEqual(chart["ruling_planet_inputs"]["actual_ascendant"]["longitude_deg"], chart["cusps"][0]["longitude_deg"])
        for case in (dict(CASE, horary_number=True), dict(CASE, horary_number=250), dict(CASE, ayanamsa="Lahiri"),
                     dict(CASE, datetime="2012-11-30T18:35:00"), dict(CASE, latitude=80)):
            with self.subTest(case=case), self.assertRaises(ValueError):
                kp_numbered.build(case)

    def test_all_houses_and_significator_conditions(self):
        chart = kp_numbered.build(CASE)
        for h in chart["cusps"]:
            house = h["house"]
            rows = chart["significators_by_house"][str(house)]
            self.assertEqual(rows["D_cusp_sign_lord"], [h["sign_lord"]])
            self.assertEqual(set(rows["B_occupants"]), {name for name, body in chart["grahas"].items() if body["house"] == house})
            for name in rows["A_in_star_of_occupant"]:
                self.assertIn(chart["grahas"][name]["star_lord"], rows["B_occupants"])
            for name in rows["C_in_star_of_owner"]:
                self.assertEqual(chart["grahas"][name]["star_lord"], h["sign_lord"])
        self.assertIn(kp_numbered.lookup(chart, ["cusps", 0, "sub_sub_lord"]), chart["grahas"])
        with self.assertRaises(ValueError):
            kp_numbered.lookup(chart, ["cusps", -1])


if __name__ == "__main__":
    unittest.main()
