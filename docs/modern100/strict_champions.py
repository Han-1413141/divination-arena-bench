"""Verify historical six-line competition coverage and aggregate adjudicated human outcomes."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUTPUT = HERE / "strict_champions.json"
FOLLOWUPS = {
    "field_editions/tianji": ("tianji_originals_after_v18", "field_editions/tianji/handoff.json"),
    "field_followups/tianji/edition": ("tianji_field02", "field_followups/tianji/freeze.json"),
    "field_round3/tianji/edition": ("chinese_contests_field03", "field_round3/tianji/freeze.json"),
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def question_set():
    with (HERE / "question_registry.csv").open(encoding="utf-8-sig", newline="") as stream:
        selected = [r for r in csv.DictReader(stream) if r["method"] == "liuyao"
                    and r["comparison"] == "strict" and r["era"] == "modern"]
    require(len(selected) == len({r["event_group"] for r in selected}) ==
            len({r["case_id"] for r in selected}) == 102, "Modern cohort changed")
    registered = {}
    for line in (HERE / "registry/events.jsonl").read_text("utf-8").splitlines():
        row = json.loads(line)
        if "liuyao" in row["native_methods"] and row.get("strict_champion_question_ids"):
            registered[row["event_id"]] = row["strict_champion_question_ids"]
    require(registered == {r["event_group"]: [r["case_id"] + ":" + r["question_id"]] for r in selected},
            "Event register and strict question register disagree")
    entries = defaultdict(dict)
    for r in selected:
        entries[r["edition"]][r["case_id"]] = r["question_id"]
    return entries


def binding(edition):
    root = REPO / edition
    manifest = root / "manifest.json"
    fingerprint = digest(manifest.read_bytes())
    if edition in FOLLOWUPS:
        public_file = FOLLOWUPS[edition][1]
        item = read(REPO / public_file)
        commitment = item.get("holder_key_commitment_sha256", item.get("scorebook_commitment_sha256"))
    else:
        public_file = "forms/extended_scorebook_commitments.json"
        item, = (v for v in read(REPO / public_file)["editions"].values()
                 if v["manifest_sha256"] == fingerprint)
        commitment = item["commitment"]
    require(item["manifest_sha256"] == fingerprint and len(commitment) == 64, "Missing binding")
    return {"edition": edition, "manifest_sha256": fingerprint, "commitment_file": public_file,
            "commitment": commitment}


def historical_grades(judge, link, questions):
    edition = link["edition"]
    if edition in FOLLOWUPS:
        directory = judge / "github_publication" / FOLLOWUPS[edition][0]
        book = read(directory / "keys.json")
        nonce = directory / "blind_nonce.bin"
    else:
        directory = judge / "github_release" / link["manifest_sha256"]
        book = read(directory / "holder_key.json")
        nonce = directory / ("scorebook_nonce.bin" if edition.endswith("ranked-recovered")
                             else "v11_gold_commitment_nonce.bin")
    data = json.dumps(book, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    salt = nonce.read_bytes()
    require(len(salt) == 32 and digest(salt + bytes(1) + data) == link["commitment"], "Opening differs")
    require(book["manifest_sha256"] == link["manifest_sha256"], "Wrong scorebook")
    result = {}
    for case, qid in questions.items():
        value = book["cases"][case][qid]["champion_hit"]
        require(type(value) is bool, "Human outcome missing")
        result[case] = value
    return result


def verify(judge=None):
    entries = question_set()
    summary = read(HERE / "human_reference_summary.json")["liuyao"]
    limits = {r["edition"]: r for r in summary["by_edition"]}
    paired = read(REPO / "study_resources/modern100_paired/manifest.json")["rows"]
    overlap = {r["case_id"] for r in paired if r["source_kind"] == "original"
               and r["case_id"] in entries.get(r["edition_root"], {})
               and r["question_ids"] == [entries[r["edition_root"]][r["case_id"]]]}
    old = read(OUTPUT) if judge is None else None
    details = []
    grades = {}
    for edition, questions in sorted(entries.items()):
        link = binding(edition)
        public = {row["id"]: row for row in read(REPO / edition / "manifest.json")["cases"]}
        for case, qid in questions.items():
            record = public[case]
            paper = REPO / edition / record["path"]
            require(record["method"] == "liuyao" and qid in record["qids"] and
                    digest(paper.read_bytes()) == record["sha256"], "Wrong question or changed paper")
        if judge is not None:
            outcomes = historical_grades(judge, link, questions)
            hits = sum(outcomes.values())
            grades.update(outcomes)
        else:
            hits = old["by_edition"][len(details)]["correct"]
        bound = limits[edition]
        require(len(questions) == bound["strict_modern"] and type(hits) is int
                and bound["hit_lower"] <= hits <= bound["hit_upper"], "Historical totals conflict")
        details.append({**link, "questions": len(questions), "correct": hits})
    wins = sum(row["correct"] for row in details)
    total = sum(row["questions"] for row in details)
    paired_hits = sum(grades[c] for c in overlap) if judge is not None else old["paired_subset"]["correct"]
    require(len(paired) == len({r["case_id"] for r in paired}) == 100 and
            len(overlap) == 94 and 0 <= paired_hits <= len(overlap) and 0 <= wins - paired_hits <= total - len(overlap),
            "Paired cohort totals conflict")
    return {"method": "liuyao", "era": "modern", "criterion": "strict",
            "registry_sha256": digest((HERE / "question_registry.csv").read_bytes()),
            "events": total, "questions": total, "correct": wins, "accuracy": wins / total,
            "by_edition": details, "paired_subset": {"total_events": len(paired),
                "covered": len(overlap), "correct": paired_hits, "accuracy_on_covered": paired_hits / len(overlap)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", type=Path, help="Holder's isolated historical grading directory")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write and args.judge is None:
        parser.error("--write requires verified historical grades")
    result = verify(args.judge)
    if args.write:
        OUTPUT.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    require(result == read(OUTPUT), "Published breakdown differs")
    print(json.dumps({"checked": "historical grades" if args.judge else "public references and arithmetic",
                      "questions": result["questions"], "correct": result["correct"],
                      "paired": result["paired_subset"]}))
