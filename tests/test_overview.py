"""Offline regression tests for the public catalogue and its search commands."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CatalogueSearch(unittest.TestCase):
    def command(self, script, *args):
        return subprocess.run([sys.executable, "-B", "-X", "utf8", script, *args],
                              cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30)

    def find(self, *args):
        result = self.command("bench.py", "find", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_knowledge_id_returns_only_public_metadata(self):
        row, = self.find("kjl001")
        self.assertEqual(row, {
            "track": "knowledge", "edition": "edition6", "version": "knowledge-v0.6.0",
            "case_id": "KJL001", "source_group": "jl-16-46-虚实", "method": "jiaoshi_yilin",
            "method_name": "焦氏易林", "paper_path": "knowledge/edition6/cases.json",
        })
        papers = json.loads((ROOT / row["paper_path"]).read_bytes())
        self.assertIn(row["case_id"], {paper["case_id"] for paper in papers})

    def test_knowledge_method_and_source_group(self):
        rows = self.find("易林")
        self.assertEqual([row["case_id"] for row in rows],
                         [f"KJL{n:03}" for n in range(1, 41)])
        self.assertEqual(self.find("JIAOSHI_YILIN", "--track", "knowledge", "--limit", "2"),
                         rows[:2])
        self.assertEqual(self.find(rows[0]["source_group"], "--track", "knowledge"), rows[:1])

    def test_field_event_and_case_id_keep_original_output(self):
        expected = {
            "event_id": "CF-E01", "case_ids": ["CF-EC-804"], "release": "field-v0.1.0",
            "native_methods": ["corti_damore"], "record_position": "line:1",
            "evidence_layer": "contemporary_participant",
            "original_path": "era_sets/evidence/native/events.jsonl",
            "record_file": "benchmarks/era_sets/evidence/native/events.jsonl",
        }
        self.assertEqual(self.find("CF-E01"), [expected])
        self.assertEqual(self.find("cf-ec-804", "--track", "field"), [expected])

    def test_shared_method_and_limit_across_tracks(self):
        field = self.find("六爻", "--track", "field")
        self.assertTrue(all("event_id" in row for row in field))
        self.assertEqual(self.find("六爻"), field)
        first = self.find("六爻", "--track", "knowledge", "--limit", "1")
        self.assertEqual(first[0]["method"], "liuyao")
        self.assertEqual(self.find("六爻", "--track", "all", "--limit", str(len(field) + 1)),
                         field + first)

    def test_track_excludes_other_records(self):
        for term, track in (("KJL001", "field"), ("CF-E01", "knowledge")):
            with self.subTest(track=track):
                result = self.command("bench.py", "find", term, "--track", track)
                self.assertEqual(result.returncode, 2)
                self.assertIn("没有匹配记录", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_generated_inventory_and_edition_links(self):
        result = self.command("evaluation/overview.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", result.stdout)
        self.assertEqual(len(links), 2)
        (field_label, field_path), (knowledge_label, knowledge_path) = links
        self.assertTrue((ROOT / field_path / "README.md").is_file())
        self.assertEqual(field_label, f"实占卷 field-v0.{int(Path(field_path).name)}.0")
        protocol = json.loads((ROOT / knowledge_path / "protocol.json").read_bytes())
        self.assertEqual(knowledge_label, f"知识卷 {protocol['version']}")


if __name__ == "__main__":
    unittest.main()
