"""Verify the 2013–2016 rune forms, their provenance groups and every supplied draw."""
from pathlib import Path
import unittest

import assist
import bench

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = "supplements/runes-followup"


class RuneFollowup(unittest.TestCase):
    def test_draws_and_question_slots(self):
        edition = bench.Edition(ROOT / DIRECTORY)
        self.assertEqual(edition.verify()["counts"], {"cases": 7, "questions": 8, "printed": 8})
        frozen = bench.read(edition.root / "assisted_inputs.json")
        self.assertEqual(frozen["manifest_sha256"], edition.sha256)
        no_poem = 0
        related_cases = []
        first_choices = []
        for cid, row in edition.index.items():
            session = assist.CaseSession(cid, "runes")
            self.assertEqual(session.sha256, frozen["cases"][cid]["assisted_paper_sha256"])
            self.assertEqual(session.lookup(["chart"]), edition.unit(cid)["chart"])
            self.assertEqual(frozen["cases"][cid]["unit_sha256"], row["sha256"])
            self.assertEqual(frozen["cases"][cid]["qids"], row["qids"])
            for q in session.lookup(["form", "questions"]):
                first_choices.append(q["options"][0])
                cast = session.lookup(["chart", q["id"], "draws"])
                guide = session.lookup(["reference", "rune_reference_by_question", q["id"], "draws"])
                for draw, item in zip(cast, guide, strict=True):
                    self.assertEqual(item["position"], draw["position"])
                    self.assertEqual(item["name_as_recorded"], draw["name"])
                    self.assertEqual(item["orientation_as_recorded"], draw["orientation"])
                    self.assertEqual(item["source_orientation"], draw["orientation_in_source"])
                    self.assertEqual(item["role"], draw["role"])
                    for key, expected in draw["reference"].items():
                        self.assertEqual(item[key], expected)
                    if draw["name"] == "Wyrd":
                        no_poem += 1
                        self.assertFalse({"glyph","poem_stanza","old_english_stanza_motif","elder_name_note"} & item.keys())
            if "related_casts" in session.lookup(["chart"]):
                related_cases.append(cid)
                for relative in session.lookup(["chart","related_casts"]):
                    self.assertTrue(relative["subject"])
                    self.assertTrue(all(r["reference"] for r in relative["draws"]))
        self.assertGreaterEqual(no_poem,1)
        self.assertEqual(len(related_cases),3)
        self.assertCountEqual(first_choices, ["是"]*4 + ["否"]*4)

    def test_related_events_and_person_overlap(self):
        edition = bench.Edition(ROOT / DIRECTORY)
        events = bench.read(ROOT/"forms/supplement_clusters.json")
        self.assertEqual(len({events[c] for c in edition.index}), 6)
        table = bench.read(ROOT/"forms/v18_rune_roles.json")
        roles = table["roles"]
        self.assertEqual(len(roles),7)
        blocks = bench.read(ROOT/"forms/v18_source_blocks.json")["blocks"]
        for label, row in roles.items():
            self.assertEqual({c for c,v in row["new_case_roles"].items() if "querent" in v},
                             {c for c,v in row["new_case_roles"].items() if "feedback" in v})
            for function in ("querent", "reader"):
                membership = {c for c,v in row["new_case_roles"].items() if function in v}
                self.assertEqual(set(blocks.get(label+"-"+function, [])),membership)
            if row["verified_older_case_roles"]:
                all_older = {x["case"] for x in row["verified_older_case_roles"]}
                self.assertEqual(set(table["cross_stratum_exclusion_blocks"][label]),
                                 all_older | row["new_case_roles"].keys())
        qgroups = [v for n,v in blocks.items() if n.endswith("-querent")]
        rgroups = [v for n,v in blocks.items() if n.endswith("-reader")]
        self.assertEqual(sorted(map(len,qgroups)),[1,1,1,1,1,2])
        self.assertEqual(sorted(map(len,rgroups)),[1,6])
