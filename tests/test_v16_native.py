"""核对两道恢复的整题、原牌版本、缺图条件和图片诊断的单案边界。"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

import assist
import bench
from order_check import rotated_question

ROOT = Path(__file__).resolve().parents[1]
PHYSICAL = ROOT / "supplements/russian-physical-targets"
IMAGE = ROOT / "archives/russian-image-identification"
RANKED = ROOT / "editions/liuyao-ranked-recovered"


class NativeAdditions(unittest.TestCase):
    def test_two_whole_original_questions(self):
        edition = bench.Edition(RANKED)
        self.assertEqual(edition.verify()["counts"], {"cases": 2, "questions": 2, "printed": 2})
        binding = bench.read(RANKED / "assisted_inputs.json")
        self.assertEqual(binding["manifest_sha256"], edition.sha256)
        for case in edition.index:
            session = assist.CaseSession(case, "liuyao")
            self.assertEqual(session.sha256, binding["cases"][case]["assisted_paper_sha256"])
            self.assertEqual(session.lookup(["form", "source_chart_observations"]),
                             edition.unit(case)["form"]["source_chart_observations"])
            question, = session.lookup(["form", "questions"])
            self.assertEqual(len(question["answer_fields"]), 3)

    def test_physical_recorded_draws_are_bound_to_questions(self):
        edition = bench.Edition(PHYSICAL)
        self.assertEqual(edition.verify()["counts"], {"cases": 6, "questions": 8, "printed": 8})
        binding = bench.read(PHYSICAL / "assisted_inputs.json")
        self.assertEqual(binding["manifest_sha256"], edition.sha256)
        for case, row in edition.index.items():
            original = edition.unit(case)
            session = assist.CaseSession(case, row["method"])
            self.assertEqual(session.sha256, binding["cases"][case]["assisted_paper_sha256"])
            self.assertEqual(session.lookup(["form", "input_condition"]), original["form"]["input_condition"])
            for qid in row["qids"]:
                board = bench.lookup(original, "question_draw", qid)
                source = board["cards_in_source_order"]
                groups = session.lookup(["reference", "by_question", qid])
                labels = [card["source_card"] for group in groups for card in group["cards"]]
                self.assertEqual(labels, [card["card"] for card in source])

    def test_two_reported_decks_are_separate_and_roles_do_not_rotate(self):
        case = "RV-7069E8083E09"
        session = assist.CaseSession(case, "tarot")
        first, second = session.lookup(["reference", "by_question", "Q1"])
        self.assertEqual(len(first["cards"]), 3)
        self.assertEqual(len(second["cards"]), 3)
        self.assertEqual(second["deck_as_recorded"], "Tarot Illuminati")
        self.assertNotIn("image", second["cards"][0])
        for card in second["cards"]:
            self.assertTrue(card["waite_smith_comparison"]["core_meaning"])
            self.assertTrue(card["waite_smith_comparison"]["extended_meaning"])
        edition = bench.Edition(PHYSICAL)
        alternate = rotated_question(edition, case, "Q1")["paper"]
        self.assertEqual(alternate["chart"], session.lookup(["chart"]))
        self.assertNotEqual(alternate["form"]["questions"][0]["options"],
                            session.lookup(["form", "questions", 0, "options"]))

    def test_missing_object_picture_is_excluded_as_a_separate_task(self):
        folder = ROOT / "archives/russian-missing-object-image"
        case = "RV-B9DD6CC8D9B6"
        unit = bench.Edition(folder).paper(case)
        self.assertIn("涂盖", unit["form"]["context"])
        self.assertNotIn("只让人看其中一个部件", unit["form"]["context"])
        self.assertNotIn(case, bench.Edition(PHYSICAL).index)
        self.assertNotIn(case, bench.Edition(IMAGE).index)
        with self.assertRaises(bench.BenchError):
            assist.CaseSession(case, "tarot")

    def test_diagnostic_archive_cannot_enter_regular_assist(self):
        module = spec_from_file_location("russian_image_archive", IMAGE / "read_case.py")
        reader = module_from_spec(module)
        module.loader.exec_module(reader)
        edition = bench.Edition(IMAGE)
        binding = bench.read(IMAGE / "assisted_inputs.json")
        self.assertEqual(binding["manifest_sha256"], edition.sha256)
        for case, row in edition.index.items():
            packet = reader.packet(case)
            self.assertEqual(bench.digest(packet), binding["cases"][case]["assisted_paper_sha256"])
            self.assertEqual(reader.lookup(packet, ["case_id"]), case)
            self.assertIn("input_condition", packet["form"])
            with self.assertRaises(bench.BenchError):
                assist.CaseSession(case, row["method"])
            with self.assertRaises(bench.BenchError):
                reader.lookup(packet, ["other_cases"])
