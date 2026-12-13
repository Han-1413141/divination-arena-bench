"""Offline cross-check of era routing, evidence files and public score status. No answer keys."""
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ERAS = ("modern", "classical", "undated", "reference")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit():
    scope = read(ROOT / "scope_index.json")
    event_path = ROOT / "evidence/native/events.jsonl"
    archive_path = ROOT / "evidence/archives/cases.jsonl"
    for path, key in [(event_path, "event_classification_sha256"),
                      (archive_path, "archive_classification_sha256"), (ROOT / "inventory.jsonl", "inventory_sha256")]:
        require(digest(path) == scope[key], f"Different source snapshot: {path.name}")
    native_rows, archive_rows = rows(event_path), rows(archive_path)
    assignments = {(r["release"], r["event_group"]): r["era_class"] for r in native_rows}
    require(len(assignments) == len(native_rows), "Duplicate original event in an edition")
    by_id = {}
    for item in native_rows:
        for case in item["case_ids"]:
            by_id.setdefault((case, item["event_group"]), set()).add(item["era_class"])
    archives = {(r["subject_path"], r["case_id"]): r["era"] for r in archive_rows if r["subject_mode"] == "one_case"}
    index = {}
    packet_ids = set()
    case_membership = {}
    for era in ERAS:
        path = ROOT / "sets" / era / "manifest.jsonl"
        require(scope["eras"][era]["scope_id"] == era + "/" + digest(path), "Frozen scope differs")
        batch = rows(path)
        require(era in ("modern", "classical") or not batch, "Unresolved material admitted to a test")
        for r in batch:
            pid, cid = r["packet_id"], r["case_id"]
            require(r["era_class"] == era and pid not in packet_ids, "Conflicting packet assignment")
            packet_ids.add(pid)
            if r["release"] == "archive":
                expected = {archives[(r["origin_path"], cid)]}
            else:
                expected = by_id[(cid, r["event_group"])]
            require(expected == {era}, f"Source and paper disagree for {cid}")
            case_membership.setdefault((cid, r["event_group"]), set()).add(era)
        primary = [r for r in batch if r["primary_variant"]]
        index[era] = {"packet_variants": len(batch), "primary_method_packets": len(primary),
                      "primary_question_appearances": sum(len(r["question_ids"]) for r in primary)}
    require(all(len(v) == 1 for v in case_membership.values()), "Same case issued across eras")
    legacy = rows(ROOT / "evidence/native/legacy_pilot.jsonl")
    require(Counter(r["era_class"] for r in legacy) == {"modern": 94, "reference": 6}, "Legacy classification differs")
    result = {"native_event_groups": dict(sorted(Counter(r["era_class"] for r in native_rows).items())),
              "separate_archive_records": dict(sorted(Counter(r["era"] for r in archive_rows).items())),
              "issuance": index, "model_requests_made": 0}
    return result


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
