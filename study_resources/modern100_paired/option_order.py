"""Freeze and issue alternate option orders for the choice items, without answer keys."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from exam import CHECKSUM, HERE, METHODS, SOURCE, Source, canonical_sha, read_plan, require, verified_paper

ORDER_FILE = HERE / "option_order.json"


def with_order(paper, positions):
    result = deepcopy(paper)
    for question in result["form"]["questions"]:
        qid = question["id"]
        if qid not in positions:
            continue
        options = question["options"]
        require(sorted(positions[qid]) == list(range(len(options))), f"Invalid option order for {qid}")
        question["options"] = [options[index] for index in positions[qid]]
    return result


def build(source, primary):
    selected = []
    for row in primary["rows"]:
        paper = verified_paper(source, row, "liuyao")
        positions = {}
        for question in paper["form"]["questions"]:
            options = question.get("options")
            if options is None:
                continue
            require(isinstance(options, list) and len(options) > 1, "Expected a multiple-choice item")
            require(all(isinstance(option, str) and option for option in options), "Invalid option content")
            require(len(set(options)) == len(options), "Multiple choices have duplicate content")
            positions[question["id"]] = list(range(1, len(options))) + [0]
        if not positions:
            continue
        condition_hashes = {}
        for method in METHODS:
            native = verified_paper(source, row, method)
            condition_hashes[method] = canonical_sha(with_order(native, positions))
        selected.append({
            "case_id": row["case_id"],
            "order_by_question": positions,
            "alternate_paper_sha256": condition_hashes,
        })
    return {
        "schema": "divination.option-order.v1",
        "primary_manifest_sha256": CHECKSUM.read_text(encoding="ascii").strip(),
        "primary_cases": len(primary["rows"]),
        "alternate_cases": len(selected),
        "alternate_papers": len(selected) * len(METHODS),
        "cases": selected,
    }


def checked_plan(primary):
    frozen = json.loads(ORDER_FILE.read_bytes())
    require(frozen["schema"] == "divination.option-order.v1", "Unknown option-order plan")
    require(frozen["primary_manifest_sha256"] == CHECKSUM.read_text(encoding="ascii").strip(), "Wrong primary manifest")
    require(frozen["primary_cases"] == len(primary["rows"]), "Wrong primary case count")
    return frozen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("freeze")
    actions.add_parser("verify")
    paper = actions.add_parser("paper")
    paper.add_argument("--method", choices=METHODS, required=True)
    paper.add_argument("--case", required=True)
    label = actions.add_parser("choice-content")
    label.add_argument("--case", required=True)
    label.add_argument("--question", required=True)
    label.add_argument("--order", choices=("primary", "alternate"), required=True)
    label.add_argument("--position", type=int, help="One-based displayed choice position", required=True)
    args = parser.parse_args()
    source = Source(args.source.resolve())
    primary = read_plan()
    if args.action in ("freeze", "verify"):
        result = build(source, primary)
        data = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        if args.action == "freeze" and not ORDER_FILE.exists():
            ORDER_FILE.write_bytes(data)
        require(ORDER_FILE.read_bytes() == data, "Option-order manifest differs")
        result = {key: value for key, value in result.items() if key != "cases"}
    else:
        frozen = checked_plan(primary)
        row = next((item for item in primary["rows"] if item["case_id"] == args.case), None)
        require(row is not None, "Case not in the paired benchmark")
        plan = next((item for item in frozen["cases"] if item["case_id"] == args.case), None)
        require(plan is not None, "Case has no choice items")
        method = args.method if args.action == "paper" else "liuyao"
        baseline = verified_paper(source, row, method)
        if args.action == "paper" or args.order == "alternate":
            result = with_order(baseline, plan["order_by_question"])
            require(canonical_sha(result) == plan["alternate_paper_sha256"][method], "Alternate paper differs")
        else:
            result = baseline
        if args.action == "choice-content":
            question = next((q for q in result["form"]["questions"] if q["id"] == args.question), None)
            choices = question.get("options") if question else None
            require(choices and 1 <= args.position <= len(choices), "Choice position outside the question")
            result = {"case_id": args.case, "question_id": args.question, "content": choices[args.position - 1]}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
