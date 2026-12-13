"""独立检查原卷题面、印度问盘、聚类及地点敏感性。没有任何标准答案。"""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import bench
import prashna_pairs as pairs

class Pairs(unittest.TestCase):
    def test_two_versions_of_same_events(self):
        report=pairs.verify(recompute=True)
        self.assertEqual((report["cases"],report["scored_slots"],report["new_events"]),(2,2,0))
        self.assertIsNone(report["target_method_human_reference"])
        manifest=pairs.read(pairs.HERE/"manifest.json")
        for row in manifest["pairs"]:
            case=row["event_id"]
            self.assertEqual(row["source_cluster"],"WH-01")
            self.assertEqual(row["event_cluster"],case)
            src,_,sha=pairs.public_origin(case)
            unit,ref=pairs.case_material(case)
            self.assertEqual(sha,row["source_sha256"])
            self.assertEqual(bench.digest(unit["form"]),row["form_sha256"])
            self.assertEqual(unit["form"],src["form"])
            self.assertEqual(row["qids"],["Q1"])
            self.assertNotIn("options",unit["form"]["questions"][0])
            self.assertNotIn("天体",unit["chart"])
            self.assertEqual(unit["chart"]["basis"]["time_role"],"question")
            self.assertEqual(len(unit["chart"]["grahas"]),9)
            self.assertEqual(len(unit["chart"]["prashna"]["house_lords"]),12)
            self.assertTrue(ref["查盘"])
            self.assertNotIn("vimshottari",unit["chart"])
            public=json.dumps((unit,ref),ensure_ascii=False)
            self.assertNotIn("http",public)
            bench.public_only(unit);bench.public_only(ref)

    def test_reported_times_precision_and_branch(self):
        expected={
            "AH8A50D28C":("2011-08-01T14:36:00+00:00","Vrishchika",{"Kumbha"}),
            "AH47DC9E12":("2011-11-02T19:05:00+00:00","Karka",{"Kanya","Tula"})}
        for case,(utc,lagna,d9) in expected.items():
            doc,_=pairs.case_material(case)
            chart=doc["chart"];s=chart["site_time_sensitivity"]
            self.assertEqual(chart["basis"]["utc"],utc)
            self.assertEqual(chart["basis"]["source_timezone"],"Europe/Moscow")
            self.assertEqual(chart["basis"]["offset_minutes"],240)
            self.assertEqual(s["scenario_count"],27)
            self.assertEqual(s["d1_lagna_signs"],[lagna])
            self.assertEqual(set(s["d9_lagna_signs"]),d9)
            for cfg in s["distinct_configurations"]:
                self.assertEqual(cfg["d9_lagna"],cfg["d9_house_signs"][0])
                for pt in cfg["d9_grahas"].values():
                    self.assertEqual(pt["rashi"],cfg["d9_house_signs"][pt["house"]-1])

    def test_reject_mislabeled_role_and_offset(self):
        real,_,_=pairs.public_origin(pairs.CASES[0])
        for modify in [{"time_role":"kickoff"},{"local_datetime":"2011-08-01T18:36:00+03:00"},{"utc":"2011-08-01T13:36:00+00:00"}]:
            bad=deepcopy(real)
            bad["chart"]["起盘依据"].update(modify)
            with self.assertRaises(ValueError):pairs.inputs_from(bad)
        for bad in ("not-a-case","..","AH00000000"):
            with self.assertRaises(ValueError):pairs.case_material(bad)

if __name__=="__main__":unittest.main()

