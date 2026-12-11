"""正反例覆盖真实盘、隔离查询以及不同术数共用事前观测。"""
from copy import deepcopy
import unittest

import assist
import bench
import method_intake


class AssistedCaseTests(unittest.TestCase):
    def test_case_and_lookup(self):
        session = assist.CaseSession("XB3F536A6C8", "liuyao")
        full = session.paper()
        self.assertTrue(full["reference"])
        self.assertEqual(session.lookup(["ten_gods", "basis"]), "divination_time")
        item = session.lookup(["form", "questions", 0])
        item.clear()
        self.assertTrue(session.lookup(["form", "questions", 0]))
        self.assertEqual(session.sha256, bench.digest(full))
        for path in (["/judge"], ["form", "questions", -1], ["case_id", "LC10"], ["chart", False]):
            with self.subTest(path=path), self.assertRaises(bench.BenchError):
                session.lookup(path)

    def test_japan_same_event(self):
        case = "SF-0468F3B28119"
        papers = [assist.CaseSession(case, m).paper() for m in ("yizhan", "yilin")]
        self.assertEqual(papers[0]["form"], papers[1]["form"])
        self.assertNotEqual(papers[0]["chart"], papers[1]["chart"])
        with self.assertRaises(bench.BenchError):
            assist.CaseSession(case, "tarot")

    def test_catalog_has_materials_for_each_entry(self):
        catalog = bench.read(method_intake.CATALOG)
        for row in catalog["entries"]:
            with self.subTest(method=row["id"]):
                self.assertEqual(method_intake.resolve(row["id"], catalog), row)
                spec = method_intake.template(row)
                self.assertTrue(spec["required_inputs"] and spec["prepared_fields"])
        self.assertEqual(method_intake.resolve("鐵板神數", catalog)["id"], "cn.tieban")

    def test_shared_observation_checks(self):
        items = [{"id": value, "name": value, "required_inputs": ["时刻"], "prepared_fields": "历表",
                  "interpretive_material": "时制", "public_interface_ids": []} for value in ("a", "b")]
        obs = {"case_id": "demo", "value": "10时", "source_ref": "local-demo", "available_at": "2010-02-01T10:00:00+08:00",
               "role": "pre_event_input", "subject_visible": True, "permitted_bindings": {"a": ["时刻"], "b": ["时刻"]}}
        bundle = {"case_id": "demo", "information_cutoff": "2010-02-01T11:00:00+08:00", "observations": {"O1": obs},
                  "bindings": {"a": {"时刻": "O1"}, "b": {"时刻": "O1"}}}
        self.assertEqual(method_intake.material(bundle, items[0])["facts"], method_intake.material(bundle, items[1])["facts"])
        for field, value in (("case_id", "different"), ("role", "feedback"), ("subject_visible", False),
                             ("available_at", "2011-01-01T10:00:00+08:00"), ("permitted_bindings", {"a": ["出生时刻"]})):
            broken = deepcopy(bundle)
            broken["observations"]["O1"][field] = value
            with self.subTest(field=field), self.assertRaises(bench.BenchError):
                method_intake.material(broken, items[0])
        bundle["bindings"]["a"].clear()
        self.assertEqual(method_intake.material(bundle, items[0])["missing_fields"], ["时刻"])


if __name__ == "__main__":
    unittest.main()
