"""python -B test_french29.py。仅使用合成牌列。"""
import json
import unittest
from copy import deepcopy

import french29 as f


def make(system, *codes):
    return {"reading_system": system, "recorded_draw": [
        {"name_as_reported": code, "role": "主牌", "order": n}
        for n, code in enumerate(codes, 1)
    ]}


class TestReference(unittest.TestCase):
    def test_all_cards(self):
        for system in ("Kapherus", "Hedge"):
            result = f.assist(make(system, *(r + s for s in f.SUITS for r in f.RANKS)))
            self.assertEqual(len(set(c["card_zh"] for c in result["cards"])), 52)
            for card in result["cards"]:
                ref = card["meanings"][0]
                self.assertTrue(ref["common_zh"] and ref["extended_zh"])
                self.assertIn(ref["source"], result["sources"])
            self.assertEqual(result, json.loads(json.dumps(result)))

    def test_separate(self):
        chart = make("Hedge / Kismet", "5q", "5q")
        for raw, role in zip(chart["recorded_draw"], ("Hedge", "Kismet")):
            raw["role"] = role
        a, b = f.assist(chart)["cards"]
        self.assertEqual(len(a["meanings"]), 1)
        self.assertEqual(b["meanings"][0]["system"], "Kismet")
        self.assertIsNone(b["meanings"][0]["common_zh"])

    def test_same_hand(self):
        result = f.assist(make("Hedge / Kapherus", "7q"))
        a, b = result["cards"][0]["meanings"]
        self.assertEqual((a["common_zh"], b["common_zh"]), ("经济困难", "努力获酬"))

    def test_orientation(self):
        chart = make("Kapherus", "Kc", "7qR", "3pD")
        chart["recorded_draw"][0]["facing_zh"] = "朝左"
        snapshot = deepcopy(chart)
        a, b, c = f.assist(chart)["cards"]
        self.assertEqual(chart, snapshot)
        self.assertEqual((a["facing_zh"], a["orientation_reported"]), ("朝左", "unknown"))
        self.assertIsNone(b["meanings"][0]["common_zh"])
        self.assertEqual((b["orientation_zh"], c["orientation_zh"]), ("逆位", "正位"))

    def test_private_and_unverified(self):
        for school in ("Hedge 相近的个人牌义", "unspecified", "Kismet", "MQS", "MSQ"):
            data = make(school, "9q")
            data["private"] = "discard"
            self.assertNotIn("discard", json.dumps(f.assist(data)))
            self.assertFalse(f.assist(data)["sources"])
        self.assertEqual(f.assist(make("Cortez / 个人牌义", "Qc"))["cards"][0]["meanings"][0]["source"], "C.Qc")

    def test_secondary_sources(self):
        chart = make("Kismet", "8f", "2q", "9f", "8fR")
        self.assertFalse(f.assist(chart)["sources"])
        data = f.assist(chart, include_case_sources=True)
        self.assertEqual([c["meanings"][0]["source"] for c in data["cards"]], ["M.1", "M.1", "M.1", None])
        self.assertNotIn("http", json.dumps(data))
        self.assertEqual(data["rules"][0]["source"], "M.1")
        others = f.assist(make("Kismet", "3p", "4f", "8q", "3q", "9p", "10p"), include_case_sources=True)
        self.assertTrue(all(c["meanings"][0]["source"] == "M.2" for c in others["cards"]))
        figures = f.assist(make("Richards", "QpR"))
        self.assertIn("R.figures", figures["sources"])
        self.assertIsNone(figures["cards"][0]["meanings"][0]["common_zh"])

    def test_invalid(self):
        for invalid in ("Xp", "Q", "10x", "KpRD"):
            with self.assertRaises(ValueError):
                f.assist(make("Hedge", invalid))
        for field, value in (("card_zh", "红心2"), ("orientation_reported", "upright")):
            chart = make("Hedge", "3pR")
            chart["recorded_draw"][0][field] = value
            with self.assertRaises(ValueError):
                f.assist(chart)


if __name__ == "__main__":
    unittest.main()
