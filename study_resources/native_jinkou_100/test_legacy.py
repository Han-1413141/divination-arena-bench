"""只测试公开材料。无需裁判目录、网络和第三方包。"""
import importlib.util
import json
import unittest
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("jinkou_legacy", ROOT / "legacy.py")
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


class PublicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r["case_id"]: r for r in adapter.legacy()}
        cls.sources = json.loads((ROOT / "sources_legacy.json").read_bytes())

    def test_registry(self):
        registry = adapter._PUBLIC / "docs/modern100/registry/events.jsonl"
        events = [json.loads(line) for line in registry.read_bytes().splitlines()]
        selected = [e for e in events if "jinkoujue" in e["native_methods"]
                    and e["release"] in {f"field-v0.{n}.0" for n in adapter._BOOKS}]
        self.assertEqual(len(selected), 34)
        self.assertEqual({e["event_id"] for e in selected}, self.rows.keys())
        self.assertEqual(len({s["cluster"] for s in self.sources.values()}), 19)
        for event in selected:
            case = event["event_id"]
            record = self.sources[case]
            self.assertEqual(record["analysis_groups"], event["analysis_groups"])
            self.assertEqual(record["release"], event["release"])
            self.assertTrue(record["url"].startswith("https://"))
            self.assertEqual(record["precision"], self.rows[case]["reference"]["precision"])

    def test_inputs(self):
        self.assertEqual(Counter(len(r["options"]) for r in self.rows.values()), {2: 20, 3: 1, 4: 13})
        self.assertEqual(Counter(r["reference"]["precision"] for r in self.rows.values()),
                         {"minute": 23, "hour_branch": 9, "approximate_hour": 2})
        for case, row in self.rows.items():
            self.assertEqual(set(row), {"case_id", "method", "chart", "reference", "question", "options"})
            self.assertEqual(row["method"], "jinkoujue")
            self.assertNotIn("://", json.dumps(row))
            chart, ref = row["chart"], row["reference"]
            self.assertEqual(chart["earth_branch"], ref["recorded_earth_branch"])
            self.assertEqual(len(chart["human_stem"]), 1)
            for key in ("noble_spirit", "general_spirit"):
                self.assertEqual(len(chart[key]["pillar"]), 2)
                self.assertTrue(chart[key]["name"])
            self.assertEqual(bool(ref["cast_local_time"]), ref["precision"] == "minute")
            if case == "F13-JK-08":
                self.assertNotIn("pillars", chart)
                self.assertNotIn("month_general", chart)
                self.assertEqual((ref["day_stem"], ref["hour_branch"]), ("丙", "未"))
                continue
            self.assertEqual(set(chart["pillars"]), {"year", "month", "day", "hour"})
            self.assertEqual(chart["pillars"], ref["pillars"])
            self.assertEqual(chart["month_general"], ref["month_general"])

    def test_transcription(self):
        for n in (10, 13):
            for row in adapter._public(n, "exam.json"):
                if row["id"] not in self.rows:
                    continue
                packet = self.rows[row["id"]]
                ref = packet["reference"]
                self.assertEqual(packet["options"], row["options"])
                self.assertEqual(ref["recorded_plate"], row.get("plate", row.get("原载盘")))
                if n == 13:
                    self.assertEqual(ref["recorded_input"], row["input"])
                    self.assertEqual(ref["rule_checks"], row["可独立复算字段"])
        self.assertEqual(self.rows["F13-JK-09"]["reference"]["earth_branch_basis"], "坐在寅方")
        self.assertEqual(self.rows["F13-JK-10"]["reference"]["earth_branch_basis"], "来向亥方")
        self.assertIn("22:53", self.rows["F16-JK-02"]["chart"]["time_note"])
        for n in (20, 21, 22, 24):
            for row in adapter._public(n, "cases.json"):
                if row["method"] == "jinkoujue":
                    self.assertEqual(self.rows[row["case_id"]], row)

    def test_reject_corruption(self):
        with self.assertRaises(ValueError):
            adapter._check(b"changed", "0" * 64)
        with self.assertRaises(ValueError):
            adapter._unique([("a", 1), ("a", 2)])


if __name__ == "__main__":
    unittest.main()
