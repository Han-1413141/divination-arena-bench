"""复验 v1.4 各包的原始输入能经统一入口生成该包自己的盘。"""
import json
from pathlib import Path
from unittest import TestCase, mock

import chart

ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8-sig"))


class PublishedExtensionRoutes(TestCase):
    def test_cross_package_chart_dispatch_offline(self):
        calls = list(read("chinese_records_next/examples.json").items())
        calls.extend(read("chinese_final_observations/examples.json").items())
        for relative in ["asia_records_next/fixtures.json", "method_support/world_records_next/vectors.json",
                         "regional_final_observations/fixtures.json"]:
            calls.extend((row["method"], row["inputs"]) for row in read(relative))
        object_fixtures = {
            "eu.pendulum": "mucem_catalogue", "eu.tea": "tea_figure2", "eu.scry": "crystal_catalogue",
            "cn.object": "museum_mirror", "cn.body": "body_sections", "cn.boneface": "bone_diagram",
            "cn.mole": "mole_sections", "cn.voice": "voice_clip", "cn.medicine_lot": "woodblock_13",
            "cn.birdlot": "bird_example", "cn.rice": "rice_living",
        }
        for method, name in object_fixtures.items():
            calls.append((method, read(f"object_records_next/examples/{name}.json")))
        for method, name in [("tajika_annual", "annual_charak"), ("jaimini_chara_karaka7", "jaimini_manual"),
                             ("kp_star_sub", "kp_recorded")]:
            calls.append((method, read(f"method_support/indic_next_fixtures/{name}.json")))
        calls.append(("kremna_five_astragals", {"witness": "IK Central Pisidia 5", "faces": [1,3,3,3,4]}))
        with mock.patch("socket.socket.connect", side_effect=AssertionError("离线排盘访问了网络")):
            for method, inputs in calls:
                with self.subTest(method=method):
                    result = chart.build(method, inputs)
                    self.assertEqual(result["method"], method)
                    self.assertTrue(result["result"])
        checked = {method for method, _ in calls}
        self.assertTrue(checked.issubset(set(chart.routes())))
        self.assertEqual(len(checked), 55)
