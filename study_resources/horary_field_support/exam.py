"""Frozen, source-linked mechanical support for Western and KP horary."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from era_sets.native import Native
from structural import numbered_kp, western

CURRENT_FIELD = 12
MANIFEST = HERE / "manifest.json"
KINDS = {"western_horary", "kp_prashna"}
ERA_MANIFEST = "era_sets/sets/modern/manifest.jsonl"


def digest(data):
    return sha256(data).hexdigest()


def encoded(doc):
    return (json.dumps(doc, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8-sig").splitlines()]


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Catalogue:
    def __init__(self, upto=CURRENT_FIELD):
        self.native = Native(ROOT)
        self.cases = {}
        registry = lines(ROOT / "docs/modern100/registry/events.jsonl")
        era_events = {
            row["event_id"] for row in registry
            if row["record_file"] == "era_sets/evidence/native/events.jsonl"
            and "western_horary" in row["native_methods"]
        }
        for row in lines(ROOT / ERA_MANIFEST):
            if row["method"] == "western_horary" and row["primary_variant"] and row["event_group"] in era_events:
                self.record(row["case_id"], {
                    "kind": row["method"], "native_method": row["method"], "event_id": row["event_group"],
                    "origin_release": row["release"], "source_sha256": row["paper_sha256"],
                    "source_index": ERA_MANIFEST, "legacy_row": row,
                })
        require(len(self.cases) == len(era_events) == 21, "Legacy Western event coverage changed")
        registry_by_case = {case: row for row in registry for case in row["case_ids"]}
        folders = [(number, f"field_round{number}/{'western_horary' if number == 6 else 'astro'}")
                   for number in range(6, upto + 1)]
        if upto >= 12:
            folders.append((12, "field_round12/astro/supplement"))
        for number, folder in folders:
            manifest = ROOT / folder / "manifest.json"
            require(
                digest(manifest.read_bytes()) == manifest.with_suffix(".sha256").read_text(encoding="ascii").strip(),
                f"Source manifest SHA-256 differs: {folder}",
            )
            source = read(manifest)
            for case, row in source["questions"].items():
                if row["method"] not in KINDS:
                    continue
                native_methods = registry_by_case[case]["native_methods"]
                self.record(case, {
                    "kind": row["method"], "native_method": (row["method"] if row["method"] in native_methods
                                                             else native_methods[0]),
                    "event_id": row["event_group"], "origin_release": f"field-v0.{number}.0",
                    "source_sha256": row["sha256"], "source_index": f"{folder}/manifest.json",
                    "source_question_id": row["question_id"],
                    "input_paper": f"{folder}/papers/{case}.json",
                    "source_key_commitment": source["answer_commitment"],
                })

    def record(self, case, row):
        require(case not in self.cases, f"Duplicate original question pack {case}")
        self.cases[case] = row

    def source_paper(self, case):
        row = self.cases[case]
        if "legacy_row" in row:
            legacy = row["legacy_row"]
            form = self.native.paper(legacy)
            require(digest(encoded(form)) == row["source_sha256"], f"{case}: original era paper SHA-256 differs")
            return form
        raw = (ROOT / row["input_paper"]).read_bytes()
        require(digest(raw) == row["source_sha256"], f"{case}: original paper SHA-256 differs")
        form = json.loads(raw)
        require(form["method"] == row["kind"] and form["case_id"] == case
                and form["form"]["question_id"] == row["source_question_id"],
                f"{case}: source paper identifiers differ")
        return form

    def render(self, case):
        row = self.cases[case]
        paper = self.source_paper(case)
        chart = paper["chart"]
        support, verification = western(chart) if row["kind"] == "western_horary" else numbered_kp(chart)
        return {**paper, "structured_assistance": support}, support, verification


def build(catalogue):
    rows = {}
    for case, source in sorted(catalogue.cases.items()):
        try:
            paper, fields, check = catalogue.render(case)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"{case}: chart field reconstruction failed: {exc}") from exc
        record = {k: v for k, v in source.items() if k != "legacy_row"}
        rows[case] = {
            **record,
            "computed_fields_sha256": digest(encoded(fields)),
            "paper_sha256": digest(encoded(paper)),
            "verification": check,
        }
    view_counts = dict(Counter(row["kind"] for row in rows.values()))
    native_counts = dict(Counter(row["native_method"] for row in rows.values()))
    return {
        "edition": "horary-field-support-v1",
        "field_release_ceiling": CURRENT_FIELD,
        "new_distinct_events": 0,
        "view_counts": view_counts,
        "native_counts": native_counts,
        "cases": rows,
    }


def score(body, row, answer_file, selected):
    require("source_key_commitment" in row,
            "This legacy key uses its original edition scorer; compare the selected option text as issued")
    original = body["form"]
    reply = answer_file.read_bytes()
    require(digest(reply) == row["source_key_commitment"], "The external key does not match the source commitment")
    answer = json.loads(reply)["answers"][body["case_id"]]
    require(answer["question_id"] == original["question_id"], "The external key has a different question")
    choices = original["options"]
    value = selected.strip()
    if value in ("", "弃答"):
        verdict = "abstained"
    elif value not in choices:
        verdict = "invalid"
    else:
        base = choices[answer["correct_base_option"]]
        verdict = "correct" if value == base else "incorrect"
    return {"case_id": body["case_id"], "status": verdict}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("freeze")
    sub.add_parser("verify")
    sub.add_parser("list")
    for action in ("paper", "lookup", "score"):
        command = sub.add_parser(action)
        command.add_argument("--case", required=True)
        if action == "score":
            command.add_argument("--key", type=Path, required=True)
            command.add_argument("--choice", required=True)
    args = parser.parse_args()
    catalogue = Catalogue()
    if args.operation in ("freeze", "verify"):
        manifest = build(catalogue)
        if args.operation == "freeze":
            with MANIFEST.open("xb") as file:
                file.write((json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode())
        require(manifest == read(MANIFEST), "Assisted horary fields differ from the frozen manifest")
        result = {
            "views": manifest["view_counts"],
            "native_methods": manifest["native_counts"],
            "new_events": 0,
            "kp_ascendant_max_arcsec": max(row["verification"]["max_ascendant_difference_arcsec"]
                                           for row in manifest["cases"].values() if row["kind"] == "kp_prashna"),
            "western_house_checks": sum(row["verification"]["house_assignments_checked_against_source"]
                                         for row in manifest["cases"].values() if row["kind"] == "western_horary"),
        }
    else:
        manifest = read(MANIFEST)
        if args.operation == "list":
            result = [{"case_id": case, "view": row["kind"], "event_id": row["event_id"], "native_method": row["native_method"]}
                      for case, row in manifest["cases"].items()]
        else:
            row = manifest["cases"].get(args.case)
            if row is None:
                parser.error("Unknown case")
            paper, support, _ = catalogue.render(args.case)
            require(digest(encoded(support)) == row["computed_fields_sha256"]
                    and digest(encoded(paper)) == row["paper_sha256"], "Requested view differs from the frozen plan")
            if args.operation == "score":
                result = score(paper, row, args.key, args.choice)
            elif args.operation == "lookup":
                result = {"case_id": args.case, "chart_lookup": support}
            else:
                result = paper
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
