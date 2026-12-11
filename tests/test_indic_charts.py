"""仅使用公开版内的离线星历与原先封存的独立数值。"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method_support import indic_charts as indic
FIX = ROOT / "method_support/indic_fixtures"

def read(name):
    return json.loads((FIX / name).read_text(encoding="utf8"))

def chart(name, args):
    return indic.build(name, args)["chart"]

def difference(a, b):
    return abs((a-b+180)%360-180)

def reference_summary():
    rows = read("ephemeris_vectors.json")
    errors = {k:[] for k in ("jyotish_9", "lagna", "ayanamsa", "qizheng_11")}
    for row in rows:
        src = row["jyotish"]
        result = chart("jyotish_natal", row["inputs"])
        errors["jyotish_9"].extend(difference(p["longitude_deg"],src["grahas"][k]) for k,p in result["grahas"].items())
        errors["lagna"].append(difference(result["lagna"]["longitude_deg"],src["lagna_deg"]))
        errors["ayanamsa"].append(difference(result["basis"]["ayanamsa_deg_including_nutation"],src["ayanamsa_deg"]))
        q = chart("qizheng_siyu",row["inputs"])
        errors["qizheng_11"].extend(difference(v["longitude_deg"],row["qizheng"][k]) for k,v in q["positions"].items())
    return {k:{"n":len(vals),"max_error_deg":round(max(vals),8)} for k,vals in errors.items()}

class IndicCharts(unittest.TestCase):
    def test_cross_engine_six_epochs(self):
        stats = reference_summary()
        for key, n, tol in [("jyotish_9",54,.025),("lagna",6,.001),("ayanamsa",6,.00015),("qizheng_11",66,.01)]:
            with self.subTest(key=key):
                self.assertEqual(stats[key]["n"],n)
                self.assertLess(stats[key]["max_error_deg"],tol)
        at_epoch = indic.astro.Time.FromTerrestrialTime(indic.EPOCH_JD_TT - 2451545)
        self.assertAlmostEqual(indic.ayanamsa(at_epoch),23+15/60+.658/3600,10)

    def test_new_delhi_sunrise_public_panchang(self):
        d = read("new_delhi.json")
        res = chart("jyotish_natal",d)
        p = res["panchanga"]
        self.assertEqual([p[k] for k in ("tithi","paksha","nakshatra","yoga","karana","vara")],
                         ["Dashami","Krishna","Swati","Sukarma","Vishti","Shani"])
        self.assertEqual(datetime.fromisoformat(p["sunrise_local"]).strftime("%H:%M"),"07:14")
        self.assertEqual(chart("jyotish_natal",dict(d,datetime="2000-01-01T06:00+05:30"))["panchanga"]["vara"],"Shukra")
        sunrise = chart("jyotish_natal",dict(d, datetime=p["sunrise_local"]))
        # Arcminute observations at New Delhi sunrise (not private event data).
        expected = {"Sun":(8,16,4),"Moon":(6,14,19),"Mars":(10,3,46),"Mercury":(8,7,22),"Jupiter":(0,1,22),
                    "Venus":(7,7,11),"Saturn":(0,16,33),"Rahu":(3,11,12),"Ketu":(9,11,12)}
        for b,(s,deg,minutes) in expected.items():
            self.assertLess(difference(sunrise["grahas"][b]["longitude_deg"],s*30+deg+minutes/60),.03)
        self.assertLess(difference(sunrise["lagna"]["longitude_deg"],8*30+15+6/60),.10)

    def test_roles_and_indian_derivations(self):
        d = read("new_delhi.json")
        for name, role in list(indic.ROLES.items())[:3]:
            res = chart(name,dict(d,time_role=role))
            self.assertEqual(len(res["grahas"]),9)
            self.assertEqual(len(set(res["D9_house_signs"])),12)
            self.assertEqual(len(set(res["D1_house_signs"])),12)
            self.assertEqual(res["grahas"]["Moon"]["nakshatra_lord"],"Rahu")
            if name == "jyotish_natal":
                spans = res["vimshottari"]["mahadasha"]
                self.assertEqual((spans[0]["lord"],spans[0]["from_age_years"],spans[-1]["to_age_years"]),("Rahu",0,120))
            else:
                self.assertNotIn("vimshottari",res)
            with self.assertRaises(ValueError):
                chart(name,dict(d,time_role="kickoff"))
        # A sign and navamsa boundary and twelve-fold wrap.
        self.assertEqual(indic.point(0.,300.)["pada"],1)
        self.assertEqual(indic.point(30.,300.)["navamsa_rashi"],"Makara")
        self.assertEqual(indic.point(360.-1e-7,0.)["nakshatra"],"Revati")

    def test_recorded_grahas_no_invented_fields(self):
        d = dict(mode="recorded_degrees", time_role="question", zodiac="sidereal", ayanamsa="Raman",
                 node_type="unspecified_in_source",house_system="whole_sign", grahas={"Moon":{"longitude":183.25}})
        res = chart("jyotish_prashna",d)
        self.assertEqual(res["basis"]["ayanamsa"],"Raman")
        self.assertEqual(res["grahas"]["Moon"]["longitude_deg"],183.25)
        self.assertEqual(res["grahas"]["Moon"]["nakshatra"],"Chitra")
        self.assertIsNone(res["lagna"])
        self.assertIsNone(res["grahas"]["Moon"]["retrograde"])
        self.assertIsNone(res["panchanga"]["tithi"])
        self.assertIn("Sun",res["missing_grahas"])
        with self.assertRaises(ValueError):
            chart("jyotish_prashna",dict(d, grahas={"Moon":{"longitude":183.25,"gold":"A"}}))

    def test_role_specific_tables_and_lookup(self):
        common = read("new_delhi.json")
        prashna = indic.build("jyotish_prashna",dict(common,time_role="question"))
        self.assertEqual(indic.lookup(prashna,["prashna","lagna_lord"]),"Jupiter")
        house_lords = indic.lookup(prashna,["prashna","house_lords"])
        self.assertEqual([row["lord"] for row in house_lords[:4]],["Jupiter","Saturn","Saturn","Jupiter"])
        self.assertTrue(all(r["lord_house"] in range(1,13) for r in house_lords))
        with self.assertRaises(ValueError):
            indic.lookup(prashna,["prashna","house_lords",-1])
        d = dict(common,time_role="candidate_time")
        windows = chart("jyotish_muhurta",d)["daylight_windows"]
        self.assertTrue(windows["candidate_in_daylight"])
        expected = {"Rahu":(3,"09:49","11:07"),"Yamaganda":(6,"13:42","15:00"),"Gulika":(1,"07:14","08:32")}
        for key,(index,start,end) in expected.items():
            win = windows["periods"][key]
            self.assertEqual(win["eighth"],index)
            self.assertEqual(win["contains_candidate"],key=="Gulika")
            for field,shown in [("start_local",start),("end_local",end)]:
                ref = datetime.fromisoformat("2000-01-01T"+shown+"+05:30")
                self.assertLessEqual(abs((datetime.fromisoformat(win[field])-ref).total_seconds()),65)
        self.assertFalse(chart("jyotish_muhurta",dict(d,datetime="2000-01-01T06:30+05:30"))["daylight_windows"]["candidate_in_daylight"])

    def test_recorded_qizheng(self):
        frm = read("qizheng_recorded.json")
        expected = read("qizheng_reference.json")
        data = chart("qizheng_siyu",frm)
        for k,v in expected["star_placements"].items():
            self.assertEqual(v, {f:data["positions"][k][f] for f in ("mansion","house")})
        self.assertEqual([r["name"] for r in data["houses_from_recorded_life"]],expected["house_names"])
        self.assertEqual(len(data["mansion_starts_as_recorded"]),28)
        self.assertEqual(data["self_by_moon"]["longitude_deg"],data["positions"]["太阴"]["longitude_deg"])
        subset = {k:v for k,v in frm.items() if k not in ("mansion_starts_as_recorded","life_deg_as_recorded")}
        subset["stars"]={"太阴":{"longitude":0.}}
        data = chart("qizheng_siyu",subset)
        self.assertEqual(len(data["missing_positions"]),10)
        self.assertIsNone(data["positions"]["太阴"]["mansion"])
        self.assertEqual(data["houses_from_recorded_life"],[])
        bad = list(frm["mansion_starts_as_recorded"])
        bad[0],bad[1] = bad[1],bad[0]
        with self.assertRaises(ValueError):
            chart("qizheng_siyu",dict(frm,mansion_starts_as_recorded=bad))

    def test_invalid_input(self):
        d=read("new_delhi.json")
        for patch in ({"gold":"A"},{"latitude":90},{"longitude":float("nan")},{"datetime":"2000-01-01T08:00"},
                      {"site_timezone":"Not/AZone"},{"datetime":"1899-01-01T00:00Z"},{"time_role":"question"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                chart("jyotish_natal",dict(d,**patch))
        with self.assertRaises(ValueError):
            chart("qizheng_siyu",dict(d,gender="male"))

if __name__=="__main__":
    unittest.main()

