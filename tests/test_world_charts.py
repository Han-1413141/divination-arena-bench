"""离线验证实际赛卷适配、历史算例、时地星历和原始投符输入。"""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from method_support.world_charts import build, explain_unit, lookup, ELDER, OLD, RUNE_ROWS, FIGURES, ROLES

DALLAS={"time_role":"documented_event","datetime":"2024-04-08T13:42:00-05:00",
        "latitude":32.78,"longitude":-96.8,"house_system":"Regiomontanus"}
# Texas eclipse, UTC 18:42, city representative location. Independent pysweph 2.10.3.6,
# Swiss Ephemeris 2.10.03 Moshier, jd_ut=2460409.279166667; generated separately.
SWE_LONS=[19.41487833,19.62000471,24.78846941,4.46324556,343.06284755,49.04905340,344.45685959]
SWE_CUSPS=[122.2464960,146.2349882,171.6020302,202.9300828,240.1857338,274.7241039,
           302.2464960,326.2349882,351.6020302,22.9300828,60.1857338,94.7241039]

class WorldChartTests(unittest.TestCase):
    def test_real_eclipse_against_independent_ephemeris(self):
        p=build("western_mundane",DALLAS)
        for value,expected in zip(lookup(p,"positions").values(),SWE_LONS):
            self.assertLess(abs(value["longitude_deg"]-expected),.01)
        for value,expected in zip(lookup(p,"house_cusps"),SWE_CUSPS):
            self.assertLess(abs(value["longitude_deg"]-expected),.0001)
        self.assertTrue(lookup(p,"aspect_pairs","Moon,Sun")[0]["within_orb"])
        self.assertEqual(lookup(p,"positions","Mercury")["motion"],"retrograde")
        self.assertEqual(len(lookup(p,"aspect_pairs")),21)
        self.assertEqual(lookup(p,"house_cusps","1")[0]["house"],1)

    def test_calendar_roles_and_whole_sign(self):
        for method,role in ROLES.items():
            p=build(method,{**DALLAS,"time_role":role,"house_system":"whole_sign"})
            self.assertEqual(lookup(p,"house_cusps","1")[0]["degree_in_sign"],0)
            self.assertEqual(lookup(p,"angles")["asc"]["sign"],"狮子")
        for change in ({"latitude":66},{"datetime":"2024-04-08T13:42:00"},{"time_role":"question"},
                       {"longitude":float("nan")},{"answer":"anything"}):
            with self.assertRaises(ValueError):build("western_mundane",{**DALLAS,**change})

    def test_lilly_degree_example_and_missing_metadata(self):
        # Christian Astrology I, chapter 1: Saturn at Gemini 10 projects sextile to Leo 10.
        p=build("western_horary",{"time_role":"question","zodiac":"tropical",
                     "planets":{"Saturn":{"longitude":70},"Moon":{"longitude":130}},"orb_degrees":0})
        a=lookup(p,"aspect_pairs","Saturn,Moon")[0]
        self.assertEqual((a["angle_deg"],a["motion"],a["within_orb"]),(60,"exact",True))
        self.assertEqual(lookup(p,"positions","Saturn")["sign"],"双子")
        self.assertIsNone(lookup(p,"positions","Moon")["house_by_longitude"])

    def test_real_lilly_ship_question_recorded_ascendant(self):
        # Lilly, Christian Astrology (1647) p. 162, merchant's 1644 consultation.
        # Only the degree verified from the commentary is transcribed.
        p=build("western_horary",{"time_role":"question","zodiac":"tropical","planets":{},
                                 "angles":{"asc":90+11+23/60}})
        self.assertEqual(lookup(p,"angles","asc")["sign"],"巨蟹")
        self.assertAlmostEqual(lookup(p,"angles","asc")["degree_in_sign"],11+23/60,6)
        self.assertEqual(len(p["chart"]["basis"]["missing_bodies"]),7)
        self.assertFalse(p["chart"]["aspect_pairs"])

    def test_cusps_wrap_and_exact_entering_house(self):
        base={"time_role":"birth","zodiac":"tropical","house_system":"equal","cusps":[(350+i*30)%360 for i in range(12)],
              "planets":{"Sun":{"longitude":350},"Moon":{"longitude":20},"Mercury":{"longitude":349.99}}}
        p=build("western_natal",base)
        for planet,expected in (("Sun",1),("Moon",2),("Mercury",12)):
            self.assertEqual(lookup(p,"positions",planet)["house_by_longitude"],expected)
        with self.assertRaises(ValueError):build("western_natal",{**base,"cusps":base["cusps"][::-1]})
        with self.assertRaises(ValueError):build("western_natal",{**base,"planets":{"Sun":{"longitude":360}}})

    def test_shield_two_input_types(self):
        mothers=["1222","2122","2212","2221"]
        p=build("geomantic_shield",{"mothers":mothers})
        q=build("geomantic_shield",{"line_counts":[3 if bit=="1" else 6 for bit in "".join(mothers)]})
        values=lookup(p,"figures")
        self.assertEqual(values,lookup(q,"figures"))
        expected=mothers+mothers+["1122","2211","1122","2211","1111","1111","2222"]
        self.assertEqual([v["dot_rows"] for v in values],expected)
        self.assertEqual(lookup(p,"figures","15")[0]["name"],"Populus")
        self.assertEqual(len(FIGURES),16)

    def test_shield_axes_use_all_four_mothers_in_order(self):
        p=build("geomantic_shield",{"mothers":["1111","2222","1112","2121"]})
        self.assertEqual([r["dot_rows"] for r in lookup(p,"figures")[4:8]],["1212","1211","1212","1221"])
        with self.assertRaises(ValueError):build("geomantic_shield",{"line_counts":[True]*16})

    def test_rune_traditions_and_missing_direction(self):
        self.assertEqual((len(ELDER),len(OLD)),(24,29))
        for method,names in [("runes",ELDER),("runes_old_english",OLD)]:
            p=build(method,{"draws":[{"name":n,"orientation":"unmarked"} for n in names]})
            self.assertTrue(all(r["orientation_as_recorded"]=="unmarked" for r in lookup(p,"draws")))
        p=build("runes",{"draws":[{"name":"Kenaz","orientation":"reversed"}]})
        self.assertEqual(lookup(p,"draws","Kenaz")[0]["old_english_glyph"],"ᚳ")
        with self.assertRaises(ValueError):build("runes",{"draws":[{"name":"Cen","orientation":"reversed"}]})

    def test_actual_three_question_contest_packet(self):
        # 先使用登记发行卷；候选路径只用于正式附卷安装之前。
        def load_json(path):
            return json.loads(path.read_text(encoding="utf-8-sig"))
        fixture_case = "EV-EA6646BBC5"
        matches=[]
        for name in ("editions.json","supplements.json"):
            for edition in load_json(ROOT/name)["editions"]:
                manifest_path=ROOT/edition["root"]/"manifest.json"
                for rec in load_json(manifest_path)["cases"]:
                    if rec["method"] == "runes" and rec["id"] == fixture_case:
                        self.assertEqual(hashlib.sha256(manifest_path.read_bytes()).hexdigest(),edition["manifest_sha256"])
                        matches.append((manifest_path,rec))
        if not matches:
            provisional=os.getenv("DIVBENCH_WORLD_TEST_RUNE_MANIFEST")
            self.assertTrue(provisional,"发行卷未登记符文案例；须提供已脱敏候选卷的 manifest.json")
            manifest_path=Path(provisional)
            matches=[(manifest_path,r) for r in load_json(manifest_path)["cases"] if r["method"] == "runes" and r["id"] == fixture_case]
        self.assertEqual(len(matches),1,"指定的三问冠军原盘必须且只能登记一次")
        manifest,rec=matches[0]
        unit_path=manifest.parent/rec["path"]
        self.assertEqual(hashlib.sha256(unit_path.read_bytes()).hexdigest(),rec["sha256"])
        unit=load_json(unit_path)
        self.assertEqual(unit["case_id"],rec["id"])
        byq=explain_unit(unit)["rune_reference_by_question"]
        self.assertEqual(list(byq),rec["qids"])
        fixture=load_json(ROOT/"method_support/world_fixtures"/f"runes_{rec['id']}_lookup.json")
        self.assertEqual(fixture,{"case_id":rec["id"],"unit_sha256":rec["sha256"],"rune_reference_by_question":byq})
        draws=[r for q in byq.values() for r in q["draws"]]
        self.assertEqual(sorted(len(r["draws"]) for r in byq.values()),[5,7,7])
        self.assertEqual(sum(r["orientation_as_recorded"]=="reversed" for r in draws),9)
        self.assertEqual(sum(r["orientation_as_recorded"]=="unmarked" for r in draws),10)
        self.assertEqual(len({r["name_as_recorded"] for r in draws}),13)
        self.assertEqual(explain_unit({"method":"tarot"}),{})

    def test_lenormand_tableau_requires_full_record_and_alignment(self):
        p=build("lenormand_grand_tableau",{"order":list(range(1,37)),"bottom_row_start":3})
        cards=lookup(p,"positions")
        self.assertEqual(cards[27]["card_name"],"男士")
        self.assertEqual((cards[32]["row"],cards[32]["column"]),(5,3))
        self.assertEqual(set(cards[32]["adjacent_ids"]),{26,27,28,34})
        with self.assertRaises(ValueError):build("lenormand_grand_tableau",{"order":[1]*36,"bottom_row_start":1})

    def test_vendor_digest(self):
        self.assertEqual(hashlib.sha256((ROOT/"method_support/world_vendor/astronomy_engine.py").read_bytes()).hexdigest(),
                 "5f3a17c0b14290d084eeb0d29b00b3139cd1703a8d30fa5eb141398a24719261")

if __name__=="__main__":unittest.main()
