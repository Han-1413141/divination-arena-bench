"""核对 v1.7 新卷的真实查盘输入，包括卢恩符的顺序及原载方向。"""
from pathlib import Path
import unittest

import assist
import bench


ROOT = Path(__file__).resolve().parents[1]
NEW_EDITIONS = (
    "editions/liuyao-ranked-23",
    "supplements/western-horary-astroland-prospective",
    "supplements/western-horary-astroland-retrospective",
    "supplements/runes-practice",
)


class NewAssistedInputs(unittest.TestCase):
    def test_every_v17_original_packet_is_bound(self):
        for directory in NEW_EDITIONS:
            edition = bench.Edition(ROOT / directory)
            commitments = bench.read(edition.root / "assisted_inputs.json")
            self.assertEqual(commitments["manifest_sha256"], edition.sha256)
            self.assertEqual(set(commitments["cases"]), set(edition.index))
            for case, row in edition.index.items():
                with self.subTest(case=case):
                    session = assist.CaseSession(case, row["method"])
                    frozen = commitments["cases"][case]
                    self.assertEqual(session.sha256, frozen["assisted_paper_sha256"])
                    self.assertEqual(frozen["qids"], row["qids"])
                    self.assertEqual(frozen["unit_sha256"], row["sha256"])

    def test_rune_guides_preserve_spread_and_orientation(self):
        edition = bench.Edition(ROOT / "supplements/runes-practice")
        for case, row in edition.index.items():
            session = assist.CaseSession(case, "runes")
            for qid in row["qids"]:
                actual = session.lookup(["reference", "rune_reference_by_question", qid])
                cast = session.lookup(["chart", qid])
                self.assertEqual(actual["layout"], cast["layout"])
                self.assertEqual(len(actual["draws"]), len(cast["draws"]))
                for registered, lookup in zip(cast["draws"], actual["draws"], strict=True):
                    self.assertEqual(lookup["name_as_recorded"], registered["name"])
                    self.assertEqual(lookup["orientation_as_recorded"], registered["orientation"])
                    self.assertEqual(lookup["position"], registered["position"])
                    self.assertEqual(lookup.get("option"), registered.get("option"))
                    self.assertTrue(lookup["glyph"] and lookup["old_english_stanza_motif"])
