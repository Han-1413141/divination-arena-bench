"""Use an external commitment opening to grade frozen single-choice papers."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from exam import Catalog, ROOT, digest, document, require
from taiwan_time.paper import Taiwan, emit


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def option_text(packet):
    section = "form" if "form" in packet and "options" in packet["form"] else "question"
    return packet[section]["options"]


def resolve(catalog, group, raw):
    opening = document(raw)
    if group == "taiwan-new":
        root = ROOT / "taiwan_time"
        manifest_raw = (root / "new_case_manifest.json").read_bytes()
        manifest = document(manifest_raw)
        commitment = document((root / "new_case_commitment.json").read_bytes())
        require(opening["manifest_sha256"] == commitment["manifest_sha256"] == digest(manifest_raw),
                "Opening is bound to another PTT edition")
        source = Taiwan()
        rows = {row["case_id"]: row for row in manifest["cases"]}
        require(len(rows) == commitment["case_count"] == 2, "PTT opening scope changed")
        for case, row in rows.items():
            public = source.rows[case]
            require(public["packets"] == row["packets"] and public["options"] == row["options"] and
                    public["question"] == row["question"], "PTT paper disagrees with its answer commitment")
        salt = bytes.fromhex(opening["salt_hex"])
        answers = opening["answers"]
        require(len(salt) == 32 and digest(salt + canonical(answers)) == commitment["salted_key_sha256"],
                "PTT opening hash differs")
        require(answers.keys() == rows.keys(), "PTT answer case IDs differ")
        return source, answers

    rows = catalog.registry(group)
    if group == "astro":
        manifest = document(catalog.read("astro", "manifest.json"))
        require(digest(raw) == manifest["answer_commitment"], "Astrology opening hash differs")
        require(opening["answers"].keys() == rows.keys(), "Astrology answer case IDs differ")
        answers = {}
        for case, entry in opening["answers"].items():
            require(entry["question_id"] == rows[case]["question_id"] and entry["correct_base_option"] in (0, 1),
                    "Astrology option ID differs")
            answers[case] = option_text(catalog.paper(group, case, "base", rows))[entry["correct_base_option"]]
    elif group == "cards":
        commitment = document(catalog.read(group, "public/commitment.json"))
        require(digest(canonical(opening)) == commitment["holder_opening_sha256"] and
                opening["manifest_sha256"] == commitment["manifest_sha256"], "Card reading opening differs")
        answers = {case: row["gold"] for case, row in opening["rows"].items()}
    else:
        commitment = document(catalog.read(group, "commitment.json"))
        salt = bytes.fromhex(opening["salt"])
        encoded = opening["answers"]
        require(digest(salt + canonical(encoded)) == commitment["digest"], "Oracle opening hash differs")
        require(encoded.keys() == rows.keys(), "Oracle answer case IDs differ")
        answers = {}
        for case, entry in encoded.items():
            base = option_text(catalog.paper(group, case, "base", rows))
            rotated = option_text(catalog.paper(group, case, "rotate", rows))
            answers[case] = base[("A", "B").index(entry["original"])]
            require(answers[case] == rotated[("A", "B").index(entry["swapped"])], "Oracle rotations disagree")
    require(answers.keys() == rows.keys(), "Opening case IDs differ")
    return rows, answers


def grade(submissions, case, options, expected):
    require(expected in options, "Expected choice is missing in this paper")
    if case not in submissions:
        return "not_received"
    choice = submissions[case]
    if choice is None or isinstance(choice, str) and choice.strip() in {"弃答", ""}:
        return "abstained"
    if not isinstance(choice, str):
        return "invalid"
    choice = choice.strip()
    if choice not in options and choice in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" and len(choice) == 1:
        index = ord(choice) - ord("A")
        choice = options[index] if index < len(options) else None
    if choice not in options:
        return "invalid"
    return "correct" if choice == expected else "incorrect"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=("astro", "cards", "oracles", "taiwan-new"), required=True)
    parser.add_argument("--order", choices=("base", "rotate", "ablation"), default="base")
    parser.add_argument("--method", help="Required for taiwan-new; optional for the three other groups")
    parser.add_argument("--opening", type=Path, required=True)
    parser.add_argument("--submissions", type=Path, required=True, help="JSON object mapping case ID to option text or letter")
    args = parser.parse_args()
    require(args.order != "ablation" or args.group == "cards", "Ablation is only available for cards")
    catalog = Catalog(False)
    index, answers = resolve(catalog, args.group, args.opening.read_bytes())
    responses = document(args.submissions.read_bytes())
    require(isinstance(responses, dict) and responses.keys() <= answers.keys(), "Unknown case in submissions")
    groups = defaultdict(Counter)
    if args.group == "taiwan-new":
        require(args.method and all(args.method in index.methods(case) for case in answers),
                "Choose one method common to both novel PTT questions")
        order = "original" if args.order == "base" else "alternate"
        for case, expected in answers.items():
            options = index.issue(case, args.method, order)["questions"][0]["options"]
            groups[(args.method, "original_post_and_later_feedback")][grade(responses, case, options, expected)] += 1
    else:
        for case, record in index.items():
            method, evidence = record["method"], record["source_layer"]
            if args.method and args.method != method:
                continue
            options = option_text(catalog.paper(args.group, case, args.order, index))
            groups[(method, evidence)][grade(responses, case, options, answers[case])] += 1
    require(groups, "No selected method")
    result = []
    for (method, evidence), counts in sorted(groups.items()):
        total = sum(counts.values())
        result.append({"method": method, "source_layer": evidence, "questions": total, "states": dict(counts),
                       "accuracy": counts["correct"] / total if not counts["not_received"] else None})
    emit({"group": args.group, "order": args.order, "by_method_and_evidence": result})


if __name__ == "__main__":
    main()
