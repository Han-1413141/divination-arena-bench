"""Issue, verify, or score the anonymous contest edition offline."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    manifest = BASE / "manifest.json"
    commitment = read(BASE / "commitment.json")
    require(digest(manifest) == commitment["manifest_sha256"], "Manifest mismatch")
    registry = read(manifest)
    rows = {row["case_id"]: row for row in registry["case_rows"]}
    require(len(rows) == registry["case_count"], "Case count or duplicate ID")
    masks = {mask["case_id"]: mask for mask in read(BASE / "mask_pixel_checks.json")}
    for case, row in rows.items():
        packet = {}
        for form, info in row["forms"].items():
            path = BASE / info["path"]
            require(digest(path) == info["sha256"], f"{case}/{form} form hash mismatch")
            packet[form] = read(path)
            require(packet[form]["case_id"] == case, f"{case}/{form} ID mismatch")
        a, b = packet["A"], packet["B"]
        require(a["chart"] == b["chart"] and a["mask"] == b["mask"], f"{case} inputs changed")
        choices = a["question"]["options"]
        require(len(set(choices)) == 3, f"{case} candidates are not distinct")
        require(b["question"]["options"] == choices[1:] + choices[:1], f"{case} bad permutation")
        require(digest(BASE / row["mask"]) == masks[case]["reproduction_sha256"], f"{case} mask hash mismatch")
    return rows, commitment


def score(path, opening_path):
    rows, commitment = verify()
    opening = read(opening_path)
    require(sha256(canonical(opening)).hexdigest() == commitment["opening_sha256"], "Answer commitment mismatch")
    require(opening["manifest_sha256"] == commitment["manifest_sha256"], "Wrong answer edition")
    require(set(opening["rows"]) == set(rows), "Wrong answer IDs")
    submitted = read(path)
    require(isinstance(submitted, dict) and set(submitted) <= set(rows), "Unexpected answer IDs")
    count = Counter({label: 0 for label in ("correct", "wrong", "invalid", "abstention")})
    for case, row in rows.items():
        choices = read(BASE / row["forms"]["A"]["path"])["question"]["options"]
        gold = opening["rows"][case]["gold"]
        require(gold in choices, f"{case} answer not in candidate list")
        chosen = submitted.get(case)
        if chosen is None or isinstance(chosen, str) and chosen.strip() in ("", "弃答"):
            count["abstention"] += 1
        elif not isinstance(chosen, str) or chosen.strip() not in choices:
            count["invalid"] += 1
        elif chosen.strip() == gold:
            count["correct"] += 1
        else:
            count["wrong"] += 1
    return count


def main():
    parser = argparse.ArgumentParser()
    tasks = parser.add_subparsers(dest="task", required=True)
    tasks.add_parser("verify")
    issue = tasks.add_parser("issue")
    issue.add_argument("case_id")
    issue.add_argument("--form", choices=("A", "B"), default="A")
    scoring = tasks.add_parser("score")
    scoring.add_argument("answers", type=Path)
    scoring.add_argument("opening", type=Path)
    args = parser.parse_args()
    if args.task == "score":
        output = score(args.answers, args.opening)
    else:
        rows, _ = verify()
        if args.task == "verify":
            output = {"verified_cases": len(rows)}
        else:
            require(args.case_id in rows, "Unknown case ID")
            output = read(BASE / rows[args.case_id]["forms"][args.form]["path"])
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
