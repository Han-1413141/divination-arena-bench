"""首问附卷的六个单案应保留原盘字段、辅助卷摘要及独立的是非换序。"""
from pathlib import Path
import unittest

import assist
import bench
from order_check import rotated_question


class RankedFirstQuestions(unittest.TestCase):
    def test_six_original_first_questions(self):
        root = Path(__file__).resolve().parents[1]
        edition = bench.Edition(root / "supplements/liuyao-first-question")
        previous = bench.read(root / "forms/v15_first_question_inputs.json")
        binding = bench.read(root / "forms/v16_first_question_inputs.json")
        self.assertEqual(binding["manifest_sha256"], edition.sha256)
        self.assertEqual(set(binding["cases"]), set(edition.index))
        self.assertEqual(edition.verify()["counts"], {"cases": 6, "questions": 6, "printed": 6})
        for case, row in edition.index.items():
            with self.subTest(case=case):
                paper = edition.paper(case)
                original = edition.unit(case)["form"]["source_chart_observations"]
                self.assertEqual(paper["form"]["source_chart_observations"], original)
                session = assist.CaseSession(case, "liuyao")
                self.assertEqual(session.sha256, binding["cases"][case]["assisted_paper_sha256"])
                prior_paper = session.paper()
                pillars = prior_paper.pop("ten_gods")
                self.assertEqual([p["ganzhi"] for p in pillars["pillars"]], original["four_pillars"])
                self.assertEqual(bench.digest(prior_paper), previous["cases"][case]["assisted_paper_sha256"])
                self.assertEqual(session.lookup(["form", "source_chart_observations"]), original)
                alternate = rotated_question(edition, case, row["qids"][0])
                self.assertEqual(alternate["paper"]["form"]["questions"][0]["options"], ["否", "是"])
                self.assertEqual(paper, edition.paper(case))
