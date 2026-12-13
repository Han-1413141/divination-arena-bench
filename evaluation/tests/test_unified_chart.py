"""统一命令使用发行仓库内的原生输入、公开赛事盘和合成规则向量。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import chart
import bench


class UnifiedChartTest(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect", "socket.socket.connect_ex", "socket.getaddrinfo"):
            blocker = patch(name, side_effect=AssertionError("离线出盘调用了网络"))
            blocker.start()
            self.addCleanup(blocker.stop)

    def test_every_registered_provider_is_listed(self):
        expected = bench.read(chart.CATALOG)["published_interfaces"]
        actual = chart.routes()
        self.assertEqual(set(actual), set(expected))
        for method, row in expected.items():
            providers = [route["entry_point"] for route in [row] + row.get("additional_routes", [])]
            self.assertEqual(list(actual[method]), providers)
        plugins = bench.read(ROOT / "chart_plugins/public_registry.json")["methods"]
        birth = bench.read(ROOT / "birth_support/methods.json")
        self.assertEqual({code for code in actual if "chart_plugins" in actual[code]}, {p["id"] for p in plugins})
        self.assertEqual({code for code in actual if "birth_support" in actual[code]}, set(birth))

    def test_all_legacy_plugin_vectors(self):
        vectors = bench.read(ROOT / "chart_plugins" / "vectors.json")
        for method, scenarios in vectors.items():
            with self.subTest(method=method):
                positive = scenarios["positive"]
                packet = chart.build(method, positive["input"], "chart_plugins")
                for key, expected in positive["expected"].items():
                    value = chart.query(packet, ["chart", *key.split(".")])["value"]
                    self.assertEqual(value, expected)

    def test_all_birth_routes_use_original_case_permissions(self):
        from birth_support import adapter

        case = bench.read(ROOT / "birth_support/examples/synthetic_case.json")
        for method in adapter.CATALOG:
            with self.subTest(method=method):
                native = chart.build(method, case, "birth_support")["result"]
                self.assertEqual(native["status"], "ok")
                self.assertEqual(native["case_id"], case["case_id"])
        restricted = {**case, "observations": []}
        result = chart.build("birth_pillars", restricted)["result"]
        self.assertEqual(result["status"], "missing_input")
        self.assertTrue(result["missing"])

    def test_choice_and_input_errors_do_not_fall_back(self):
        obs = {"upward_faces": [["flat", "convex"]]}
        with self.assertRaisesRegex(ValueError, "多个实现"):
            chart.build("jiaobei", obs)
        for provider in ("chart_plugins", "method_support.recorded_practices"):
            packet = chart.build("jiaobei", obs, provider)
            self.assertEqual(packet["provider"], provider)
            self.assertEqual(chart.query(packet, ["chart", "throws", 0, "form"])["value"], "圣筊")
        with self.assertRaisesRegex(ValueError, "未登记实现"):
            chart.build("jiaobei", obs, "os")
        with self.assertRaisesRegex(ValueError, "程序 ID"):
            chart.build("invalid_method", {})
        with patch.object(chart, "_read_input", side_effect=AssertionError("不应读取单案")):
            with self.assertRaisesRegex(ValueError, "未登记实现"):
                chart.main(["build", "jiaobei", "--provider", "os"])
        with self.assertRaises(ValueError):
            chart.build("jiaobei", {**obs, "notes": {"official_answer": "example"}}, "chart_plugins")
        with self.assertRaises(ValueError):
            chart.build("tarot_rws", {"name": "The Fool"}, "chart_plugins")

    def test_card_reference_accepts_native_unit_and_single_card(self):
        unit = bench.read(ROOT / "editions/lenormand-ranked/data/petit_lenormand/LNE5CA038C26.json")
        packet = chart.build("petit_lenormand", unit, "reference_cards")
        first = chart.query(packet, ["by_question", "Q1", 0, "cards", 0, "name_zh"])
        self.assertEqual(first["value"], "树")
        reading = chart.build("tarot_rws", {"name": "The Fool", "orientation": "reversed"}, "reference_cards")
        self.assertEqual(reading["result"]["orientation"], "逆位")
        self.assertEqual(chart.build("moon_oracle", {"name": "圣水"})["result"]["name_zh"], "圣水")
        with self.assertRaisesRegex(ValueError, "牌系"):
            chart.build("tarot_rws", unit, "reference_cards")

    def test_five_astragals_preserve_order_and_indices(self):
        record = {"witness": "IK Central Pisidia 5", "faces": [6, 1, 1, 4, 1]}
        packet = chart.build("kremna_five_astragals", record)
        self.assertEqual(chart.query(packet, ["observed_faces", "0"])["value"], 6)
        self.assertEqual(chart.query(packet, ["edition_entry", "section"])["value"], "XI")
        for fields in (["observed_faces", "-1"], ["observed_faces", 5], ["absent"], []):
            with self.assertRaises(ValueError):
                chart.query(packet, fields)

    def test_other_provider_families_use_native_inputs(self):
        pairs = [
            ("qizheng_siyu", bench.read(ROOT / "method_support/indic_fixtures/qizheng_recorded.json"),
             "method_support.indic_charts"),
            ("wuyin_xingli", bench.read(ROOT / "chinese_special_v13/examples/wuyin_xingli.json"), "chinese_special_v13"),
            ("runes", {"draws": [{"name": "Kenaz", "orientation": "reversed"}]}, "method_support.world_charts"),
            ("merindinlogun", {"convention": "horniman_2017.34.6", "open_count": 6}, "method_support.other_traditions"),
        ]
        for method, inputs, provider in pairs:
            with self.subTest(method=method):
                packet = chart.build(method, inputs, provider)
                self.assertEqual(packet["provider"], provider)
                if method == "merindinlogun":
                    self.assertEqual(chart.query(packet, ["edition_figure"])["value"], "obará")
                else:
                    self.assertTrue(packet["result"]["chart"])

    def test_extension_module_and_named_function(self):
        # 复用仓内真实双参数函数，模拟登记了薄包装的不同地区版式。
        routes = {"published_interfaces": {
            "jiaobei": {"entry_point": "regional.test.default", "builder_module": "chart_plugins"},
            "runes": {"entry_point": "regional.test.named", "builder_module": "method_support.world_charts",
                      "builder_function": "runes"},
            "invalid": {"entry_point": "regional.test.external", "builder_module": "os", "builder_function": "getenv"}}}
        with tempfile.TemporaryDirectory() as folder:
            catalog = Path(folder) / "catalog.json"
            catalog.write_text(json.dumps(routes), encoding="utf-8")
            with patch.object(chart, "CATALOG", catalog):
                first = chart.build("jiaobei", {"upward_faces": [["flat", "flat"]]})
                self.assertEqual(chart.query(first, ["chart", "throws", 0, "form"])["value"], "笑筊")
                second = chart.build("runes", {"draws": [{"name": "Kenaz", "orientation": "reversed"}]})
                self.assertEqual(chart.query(second, ["draws", 0, "name_as_recorded"])["value"], "Kenaz")
                with self.assertRaisesRegex(ValueError, "发行目录缺少"):
                    chart.build("invalid", {})

    def test_real_cli_stdin_and_error_exit(self):
        cmd = [sys.executable, "-X", "utf8", "-B", str(ROOT / "chart.py"), "query", "--method",
               "kremna_five_astragals", "--input", "-", "--field", "edition_entry", "--field", "section"]
        sample = {"witness": "IK Central Pisidia 5", "faces": [6, 1, 1, 4, 1]}
        run = subprocess.run(cmd, input=json.dumps(sample), cwd=ROOT, capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["value"], "XI")
        bad = subprocess.run(cmd, input='{"faces":5,"faces":6}', cwd=ROOT, capture_output=True, encoding="utf-8")
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(json.loads(bad.stderr)["status"], "error")


if __name__ == "__main__":
    unittest.main()

