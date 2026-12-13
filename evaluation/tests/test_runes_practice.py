"""Check the native rune edition against public event and source-account registrations."""
import unittest
from pathlib import Path

import bench

ROOT = Path(bench.__file__).resolve().parent
EDITION = "supplements/runes-practice"


class NativeRuneCases(unittest.TestCase):
    def test_edition_event_counts_and_historical_condition(self):
        registry = bench.read(ROOT / "supplements.json")
        record, = (entry for entry in registry["editions"] if entry["root"] == EDITION)
        edition = bench.Edition(ROOT / EDITION)
        self.assertEqual((len(edition.index), record["scored_targets"]), (3, 3))
        self.assertEqual(record["manifest_sha256"], edition.sha256)
        self.assertEqual({e["method"] for e in edition.index.values()}, {"runes"})
        each_event = bench.read(ROOT / "forms/supplement_clusters.json")
        self.assertEqual(len({each_event[c] for c in edition.index}), 3)
        reference = bench.read(ROOT / "results/international_human_reference.json")["by_edition"][EDITION]
        self.assertEqual(reference["manifest_sha256"], edition.sha256)
        self.assertEqual(reference["formal_first_place_items"], 0)
        row, = reference["observations"]
        self.assertEqual((row["reference"], row["correct"], row["total"]), ("recorded_rune_reader_prereveal", 3, 3))
        commitment = bench.read(ROOT / "forms/extended_scorebook_commitments.json")["editions"][EDITION]
        self.assertEqual((commitment["commitment"], commitment["manifest_sha256"]), (record["scorebook_commitment"], edition.sha256))

    def test_source_roles_are_tracked_across_editions(self):
        edition = bench.Edition(ROOT / EDITION)
        roles = bench.read(ROOT / "forms/v17_rune_roles.json")["roles"]
        blocks = bench.read(ROOT / "forms/v17_source_blocks.json")["blocks"]
        for role in ("querent", "reader"):
            self.assertCountEqual((r["case"] for r in roles.values() if r["role"] == role), edition.index)
        for label, row in roles.items():
            linked = {c["case"] for c in row["previously_registered_case_roles"] if c["role"] in {"draw_provider", "opener"}}
            self.assertEqual(set(blocks[label]), {row["case"]} | linked)
        shared, = (row for row in roles.values() if row["previously_registered_case_roles"])
        self.assertEqual(len({r["case"] for r in shared["previously_registered_case_roles"]}), 5)
