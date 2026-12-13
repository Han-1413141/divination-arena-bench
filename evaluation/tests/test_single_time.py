"""使用合成的月份、日期和相对天数验证公开应期评分入口。"""
import unittest

import bench


class SingleTimePrediction(unittest.TestCase):
    def setUp(self):
        self.slot = {
            "kind": "all",
            "parts": {
                "结果": {"kind": "exact", "expected": "合成结果"},
                "应期": {
                    "kind": "recorded_time_prediction", "expected": "丙午日",
                    "month_ganzhi": "甲辰", "day_ganzhi": "丙午",
                    "civil_date": "2032-04-10", "days_after_cast": 4,
                },
            },
        }

    def grade(self, time, outcome="合成结果"):
        return bench.short_hit({"结果": outcome, "应期": time}, self.slot, {})

    def test_month_day_or_offset(self):
        for value in ("辰月", "丙午日", "甲辰月午日", "4月10日", "2032/4/10",
                      "4", "四月上旬"):
            with self.subTest(value=value):
                if value == "四月上旬":
                    self.assertIsNone(self.grade(value))
                else:
                    self.assertIs(self.grade(value), True)

    def test_wrong_component_or_multiple_forecasts(self):
        for value in ("辰月未日", "巳月午日", "午日或未日", "辰月，午、未日",
                      "午日、未日", "4月9日到4月10日", "4月9日", "第5日"):
            with self.subTest(value=value):
                self.assertIs(self.grade(value), False)
        self.assertIs(self.grade("午日", "另一结果"), False)

    def test_equivalent_fields_and_ambiguous_wording(self):
        self.assertIs(self.grade("午日，甲辰月"), True)
        self.assertIs(self.grade("丙午日、午日"), True)
        self.assertIsNone(self.grade("周六下午"))
        self.assertIsNone(self.grade("4日"))
