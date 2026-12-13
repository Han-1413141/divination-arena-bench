from copy import deepcopy
from fractions import Fraction
import unittest

import assist
import bench
from options_study import position


class PositionStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.edition = position.open_plan(position.ROOT / "options_study/runes_example.json")
        cls.case = cls.plan["cases"][0]["case"]
        cls.original = assist.CaseSession(cls.case, "runes").paper()
        cls.questions = {q["id"]: q for q in cls.original["form"]["questions"]}
        # 构造的评分册把每问原第一选项当作正确项，完全不使用真实结局。
        cls.key = {"cases": {cls.case: {qid: {"kind": "choice", "expected": q["options"][0]}
                                       for qid, q in cls.questions.items()}}}

    def responses(self, value):
        return {"plan_sha256": bench.digest(self.plan), "runs": {
            run: {"paper_sha256": spec["paper_sha256"], "status": "completed",
                  "answers": {qid: value(qid) for qid in self.questions}}
            for run, spec in self.plan["runs"].items()}}

    def score(self, answers):
        return position.grade(self.plan, self.edition, answers, self.key)["runes"]

    def test_single_case_one_primary_and_all_positions(self):
        self.assertEqual(len(self.plan["runs"]), 17)
        for qid, runs in self.plan["cases"][0]["targets"].items():
            orderings = []
            for run in runs:
                packet = position.render(self.plan, self.edition, run)
                restored = deepcopy(packet)
                for q in restored["form"]["questions"]:
                    if q["id"] == qid:
                        orderings.append(q["options"])
                        q["options"] = self.questions[qid]["options"]
                self.assertEqual(restored, self.original)
            self.assertEqual(len(set(runs)), len(self.questions[qid]["options"]))
            for column in zip(*orderings):
                self.assertCountEqual(column, self.questions[qid]["options"])

    def test_position_weighting_uses_one_vote_per_question(self):
        fixed_a = self.score(self.responses(lambda _: "Ａ"))
        self.assertEqual(fixed_a["primary_accuracy"], 1)
        avg = sum(Fraction(1, len(q["options"])) for q in self.questions.values()) / 3
        self.assertEqual(fixed_a["mean_accuracy_over_positions_per_item"], float(avg))
        self.assertEqual(fixed_a["accuracy_correct_at_every_position"], 0)
        fixed_text = self.score(self.responses(lambda qid: self.questions[qid]["options"][0]))
        self.assertEqual(fixed_text["accuracy_correct_at_every_position"], 1)

    def test_incomplete_inputs_and_mixed_papers(self):
        responses = self.responses(lambda _: "Z")
        self.assertEqual(self.score(responses)["mean_accuracy_over_positions_per_item"], 0)
        run = next(r for r, s in self.plan["runs"].items() if s["offset"])
        responses["runs"][run]["status"] = "unknown"
        partial = self.score(responses)
        self.assertIsNone(partial["mean_accuracy_over_positions_per_item"])
        self.assertEqual(partial["complete_items_all_positions"], 2)
        self.assertEqual(partial["primary_accuracy"], 0)
        responses["runs"][run]["paper_sha256"] = "wrong-paper"
        with self.assertRaises(bench.BenchError):
            self.score(responses)
