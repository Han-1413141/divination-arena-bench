"""外部原例与负例。只使用本地星历和随附的数值摘要。"""
import hashlib
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from method_support import indic_next as mod

FIX=ROOT/"method_support/indic_next_fixtures"
def load(name):
    return json.loads((FIX/name).read_bytes())
def packet(method,obs):
    return mod.build(method,obs)["chart"]
def digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def abs_gap(a,b):
    return abs((a-b+180)%360-180)

class IndicMethods(unittest.TestCase):
    def test_tajika_charak_printed_and_exact(self):
        base=load("annual_charak.json")
        recorded=packet("tajika_annual",base)
        self.assertEqual(recorded["year_of_life"],41)
        self.assertEqual(recorded["muntha"]["sign"],"Dhanu")
        self.assertEqual(recorded["muntha"]["whole_sign_house"],2)
        self.assertEqual(recorded["annual_lagna"]["rashi"],"Vrishchika")
        self.assertLess(abs(recorded["annual_lagna"]["rashi_in_deg"]-(9+26/60)),.03)
        expected={"Sun":(4,3,50),"Moon":(1,9,40),"Mars":(7,7,42),"Mercury":(4,18,20),
                  "Jupiter":(8,9,38),"Venus":(4,21,45),"Saturn":(6,17,13)}
        for k,(sign,d,m) in expected.items():
            self.assertLess(abs_gap(recorded["annual_grahas"][k]["longitude_deg"],30*sign+d+m/60),.06)
        self.assertNotEqual(recorded["annual_sun_minus_natal_deg"],0)
        exact={k:v for k,v in base.items() if k!="return_datetime"}
        exact["mode"]="exact_lahiri_solar_return"
        result=packet("tajika_annual",exact)
        self.assertLess(abs(result["annual_sun_minus_natal_deg"]),.000001)
        external=datetime.fromisoformat("1984-08-20T07:48:22.753142+00:00")
        self.assertLess(abs((datetime.fromisoformat(result["return_utc"])-external).total_seconds()),30)
        self.assertEqual(result["muntha"],recorded["muntha"])
        self.assertEqual(result["basis"]["annual_chart"]["time_role"],"annual_revolution")
        self.assertEqual(len(result["whole_sign_houses"]),12)

    def test_tajika_reject_wrong_temporal_roles(self):
        base=load("annual_charak.json")
        for edit in ({"time_role":"question"},{"completed_years":0},{"return_datetime":"1983-08-20T13:17:29+05:30"},
                     {"return_site":dict(base["return_site"],longitude=100)},{"completed_years":True},
                     {"birth":dict(base["birth"],gold="A")},{"return_datetime":"1984-08-20T13:17:29+04:00"}):
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                mod.build("tajika_annual",dict(base,**edit))

    def test_jaimini_manual_original(self):
        p=packet("jaimini_chara_karaka7",load("jaimini_manual.json"))
        self.assertEqual([r["graha"] for r in p["karakas"]],["Mars","Venus","Saturn","Sun","Mercury","Jupiter","Moon"])
        self.assertEqual(p["karakamsha"],"Mithuna")
        self.assertEqual((p["ak"],p["dk"]),("Mars","Moon"))

    def test_jaimini_independent_birth_chart(self):
        sample=load("jaimini_new_delhi.json")
        info=mod.build("jaimini_chara_karaka7",sample)
        rows=mod.lookup(info,["karakas"])
        external=[("Sun",28,23),("Mars",27,29),("Saturn",26,8),("Mercury",25,26),
                  ("Moon",18,55),("Venus",7,50),("Jupiter",5,36)]
        self.assertEqual([x["graha"] for x in rows],[x[0] for x in external])
        for row,(_,deg,minute) in zip(rows,external):
            self.assertLess(abs(row["degree_in_sign"]-deg-minute/60),.025)
        self.assertEqual(mod.lookup(info,["karakamsha"]),"Meena")

    def test_jaimini_ties_and_exclusions(self):
        base=load("jaimini_manual.json")
        vals=base["longitudes_arcsec"]
        for edit in ({"time_role":"question"},{"zodiac":"tropical"},{"longitudes_arcsec":dict(vals,Sun=vals["Moon"]+30*3600)},
                     {"longitudes_arcsec":dict(vals,Rahu=0)},{"longitudes_arcsec":dict(vals,Sun=True)}):
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                mod.build("jaimini_chara_karaka7",dict(base,**edit))

    def test_kp_two_external_tables(self):
        rows=mod.kp_rows()
        self.assertEqual(len(rows),249)
        self.assertEqual(len({row["sub_start_arcsec"] for row in rows}),243)
        seen=set()
        for fname in ("kp_reference_digest.json","kp_reference_pdf_digest.json"):
            meta=load(fname)
            skip=meta.get("differing_numbers",[r["number"] for r in meta.get("external_mismatches",[])])
            subset=[r for r in rows if r["number"] not in skip]
            self.assertEqual(len(subset),meta["exact_rows"])
            self.assertEqual(digest([[r[k] for k in meta["five_fields"]] for r in subset]),meta["normalized_exact_rows_sha256"])
            seen.update(r["number"] for r in subset)
        self.assertEqual(seen,set(range(1,250)))
        self.assertTrue(all(a["end_arcsec"]==b["start_arcsec"] for a,b in zip(rows,rows[1:])))
        while_start=packet("kp_star_sub",{"mode":"recorded_horary_number","time_role":"numbered_question","horary_number":150})
        self.assertEqual(while_start["ascendant_arcsec"],(210+5)*3600+26*60+40)
        self.assertEqual(while_start["interval"]["sub_lord"],"Mercury")

    def test_kp_actual_chart_planets_and_cusp(self):
        obs=load("kp_recorded.json")
        result=packet("kp_star_sub",obs)
        self.assertEqual(result["basis"]["time_role"],"birth")
        self.assertEqual(result["basis"]["ayanamsa_arcsec_as_recorded"],(22*60+33)*60)
        exp={"Sun":("Jupiter","Mercury"),"Moon":("Jupiter","Sun"),"Mars":("Moon","Venus"),
             "Mercury":("Saturn","Mars"),"Jupiter":("Venus","Jupiter"),"Saturn":("Sun","Mercury"),
             "Venus":("Ketu","Jupiter"),"Rahu":("Saturn","Moon"),"Ketu":("Moon","Mars"),
             "Cusp1":("Mercury","Moon")}
        self.assertEqual({k:(r["star_lord"],r["sub_lord"]) for k,r in result["points"].items()},exp)

    def test_kp_timed_explicit_ayanamsa(self):
        obs=load("kp_j2000.json")
        result=packet("kp_star_sub",obs)
        ex={"Sun":256.6125308,"Moon":199.5673865,"Mercury":248.1328861,"Venus":217.8094094,
            "Mars":304.2069244,"Jupiter":1.4966414,"Saturn":16.6392501,"Rahu":101.2842572}
        for name,degree in ex.items():
            self.assertLess(abs_gap(result["points"][name]["longitude_arcsec"]/3600,degree),.006)
        self.assertIn("Asc",result["points"])
        self.assertNotIn("Cusp2",result["points"])
        for bad in (dict(obs,ayanamsa="Lahiri"),dict(obs,node_type="unknown"),{k:v for k,v in obs.items() if k!="ayanamsa_arcsec"}):
            with self.assertRaises(ValueError):
                mod.build("kp_star_sub",bad)

    def test_kp_boundaries_and_invalid_inputs(self):
        base=load("kp_recorded.json")
        # Segment 22/23 splits the same Sun-Rahu subdivision at 0 Taurus.
        z=packet("kp_star_sub",dict(base,longitudes_arcsec={"Sun":108000,"Moon":107999}))["points"]
        self.assertEqual((z["Moon"]["number"],z["Sun"]["number"]),(22,23))
        self.assertEqual(z["Moon"]["star_lord"],z["Sun"]["star_lord"])
        self.assertEqual(z["Moon"]["sub_lord"],z["Sun"]["sub_lord"])
        for patch in ({"longitudes_arcsec":{"Cusp1":1296000}},{"longitudes_arcsec":{"answer":3}},
                      {"ayanamsa":"Lahiri"},{"cusp_system":"whole_sign"},{"zodiac":"tropical"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                mod.build("kp_star_sub",dict(base,**patch))
        for n in (0,250,3.0,True):
            with self.assertRaises(ValueError):
                mod.build("kp_star_sub",dict(mode="recorded_horary_number",time_role="numbered_question",horary_number=n))

if __name__=="__main__":
    unittest.main()

